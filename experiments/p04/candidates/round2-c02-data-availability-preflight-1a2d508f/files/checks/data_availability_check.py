#!/usr/bin/env python3
"""
Data availability preflight check for quantitative research harness.

Checks existence of required input files before candidate execution,
providing explicit error messaging if missing.
"""

import os
import sys
import json
from pathlib import Path

def check_data_availability(task_id: str, data_dir: str = '/data') -> dict:
    """
    Check if required input files for the given task exist.
    
    Args:
        task_id: The task identifier (e.g., 'amount_dev', 'open_dev').
        data_dir: Root directory containing task data.
    
    Returns:
        Dict with keys:
            - ok: bool, True if all required files exist.
            - missing: list of missing file paths if any.
            - message: human-readable status.
    """
    # Map task IDs to expected input files (based on typical harness structure)
    # This mapping can be extended as new tasks are added.
    task_files = {
        'amount_dev': ['amount_dev.csv'],
        'open_dev': ['open_dev.csv'],
        'close_dev': ['close_dev.csv'],
        'volume_dev': ['volume_dev.csv'],
        'high_dev': ['high_dev.csv'],
        'low_dev': ['low_dev.csv'],
        # Add more task‑to‑file mappings as needed
    }
    
    required = task_files.get(task_id, [])
    missing = []
    for filename in required:
        filepath = Path(data_dir) / filename
        if not filepath.exists():
            missing.append(str(filepath))
    
    ok = len(missing) == 0
    message = (
        f"All required data files present for task '{task_id}'."
        if ok else
        f"Missing required data files for task '{task_id}': {', '.join(missing)}"
    )
    return {
        'ok': ok,
        'missing': missing,
        'message': message
    }

if __name__ == '__main__':
    # When run directly, read task_id from environment or first argument
    task_id = os.environ.get('TASK_ID', '')
    if not task_id and len(sys.argv) > 1:
        task_id = sys.argv[1]
    
    if not task_id:
        print(json.dumps({
            'ok': False,
            'missing': [],
            'message': 'No task_id provided.'
        }))
        sys.exit(1)
    
    result = check_data_availability(task_id)
    print(json.dumps(result))
    sys.exit(0 if result['ok'] else 1)