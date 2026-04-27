"""
preprocess.py
-------------
Timestamp standardisation, campus calibration, data cleaning pipeline.

Handles the three Kaggle datasets used as proxy data for Keele University campus:
  - PKLot Parking Occupancy  (695,899 records, custom DD/MM/YYYY HH:MM)
  - CNRPark+EXT Occupancy    (144,965 records, ISO 8601)
  - Smart Parking Sensor     ( 49,120 records, Unix epoch)

Usage:
  python preprocess.py

Outputs:
  data/processed/unified_parking.csv  (~150,000 records after filtering)
"""

import os
import logging
import pandas as pd
import numpy as np

logging.basicConfig(level=logging.INFO, format='%(levelname)s  %(message)s')
log = logging.getLogger(__name__)

RAW_DIR       = os.path.join('data', 'raw')
PROCESSED_DIR = os.path.join('data', 'processed')

DATASETS = [
    {
        'name':     'PKLot',
        'filename': 'pklot_occupancy.csv',
        'ts_col':   'LastUpdated',
        'occ_col':  'Occupied',
        'format':   'custom',
    },
    {
        'name':     'CNRPark',
        'filename': 'cnrpark_occupancy.csv',
        'ts_col':   'timestamp',
        'occ_col':  'occupancy',
        'format':   'iso',
    },
    {
        'name':     'SmartParking',
        'filename': 'smart_parking.csv',
        'ts_col':   'updated_at',
        'occ_col':  'lot_occupied',
        'format':   'unix',
    },
]


def standardise_timestamps(df, source_format, ts_col='timestamp'):
    """
    Normalise timestamps to a uniform 15-minute interval format.

    Handles three source formats:
      'unix'   — Unix epoch (seconds since 1970-01-01)
      'iso'    — ISO 8601 string (YYYY-MM-DDTHH:MM)
      'custom' — custom date string (DD/MM/YYYY HH:MM)
    """
    df = df.copy()

    if source_format == 'unix':
        df['timestamp'] = pd.to_datetime(df[ts_col], unit='s')
    elif source_format == 'iso':
        df['timestamp'] = pd.to_datetime(df[ts_col])
    elif source_format == 'custom':
        df['timestamp'] = pd.to_datetime(df[ts_col],
                                          format='%d/%m/%Y %H:%M')
    else:
        raise ValueError(f"Unknown timestamp format: {source_format!r}")

    # Round to 15-minute intervals
    df['timestamp'] = df['timestamp'].dt.floor('15min')

    # Filter to Keele enforcement hours (08:00–18:00, weekdays)
    df = df[df['timestamp'].dt.weekday < 5]
    df = df[df['timestamp'].dt.hour.between(8, 17)]

    # Calibrate to ~2,000 bays
    if 'bay_id' in df.columns:
        df['bay_id'] = df['bay_id'] % 2000
    else:
        df['bay_id'] = np.arange(len(df)) % 2000

    return df


def clean(df, occ_col):
    """Remove nulls, duplicates, and encode occupancy as binary 0/1."""
    df = df.dropna(subset=['timestamp', occ_col])
    df = df.drop_duplicates(subset=['timestamp', 'bay_id'])
    df['occupancy'] = df[occ_col].astype(int)
    return df


def process_dataset(cfg):
    path = os.path.join(RAW_DIR, cfg['filename'])
    if not os.path.exists(path):
        log.warning('Not found — skipping: %s', path)
        return pd.DataFrame()

    log.info('Loading %s ...', cfg['name'])
    df = pd.read_csv(path, low_memory=False)
    log.info('  Raw rows: %d', len(df))

    df = standardise_timestamps(df, cfg['format'], ts_col=cfg['ts_col'])
    df = clean(df, cfg['occ_col'])

    df = df[['timestamp', 'bay_id', 'occupancy']].copy()
    df['source'] = cfg['name']
    log.info('  After cleaning: %d rows', len(df))
    return df


def main():
    os.makedirs(PROCESSED_DIR, exist_ok=True)

    frames = [process_dataset(cfg) for cfg in DATASETS]
    frames = [f for f in frames if not f.empty]

    if not frames:
        log.error(
            'No raw CSV files found in %s.\n'
            'Download the three Kaggle datasets and place them there.\n'
            'See README.md for dataset links and exact filenames.',
            RAW_DIR,
        )
        return

    unified = pd.concat(frames, ignore_index=True).sort_values('timestamp')
    out = os.path.join(PROCESSED_DIR, 'unified_parking.csv')
    unified.to_csv(out, index=False)
    log.info('Unified dataset saved → %s  (%d records, %d sources)',
             out, len(unified), len(frames))


if __name__ == '__main__':
    main()
