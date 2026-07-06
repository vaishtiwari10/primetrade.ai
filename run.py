import argparse
import os
import sys
import time
import json
import logging
from datetime import datetime
import yaml
import numpy as np
import pandas as pd
import random

def main():
    # 1. Parse command line arguments
    parser = argparse.ArgumentParser(description="MLOps Batch Job trading signal pipeline")
    parser.add_argument("--input", required=True, help="Path to input data CSV")
    parser.add_argument("--config", required=True, help="Path to YAML config file")
    parser.add_argument("--output", required=True, help="Path to output metrics JSON")
    parser.add_argument("--log-file", required=True, help="Path to log file")
    
    args = parser.parse_args()
    
    # 2. Setup logging
    # Ensure log directory exists
    log_dir = os.path.dirname(args.log_file)
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
        
    logger = logging.getLogger("mlops_batch_job")
    logger.setLevel(logging.INFO)
    
    # Clean existing handlers
    if logger.hasHandlers():
        logger.handlers.clear()
        
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
    
    # File handler
    file_handler = logging.FileHandler(args.log_file, encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    # Stderr handler for console logs (stdout is reserved for final JSON output)
    stream_handler = logging.StreamHandler(sys.stderr)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)
    
    logger.info("Job started at %s", datetime.now().isoformat())
    
    # Helper for writing error outputs
    def write_error(err_msg, ver="v1"):
        logger.error("Job failed: %s", err_msg)
        error_data = {
            "version": ver,
            "status": "error",
            "error_message": err_msg
        }
        try:
            out_dir = os.path.dirname(args.output)
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            with open(args.output, "w", encoding='utf-8') as ef:
                json.dump(error_data, ef, indent=4)
            # Print error JSON to stdout
            print(json.dumps(error_data))
        except Exception as ex:
            logger.critical("Failed to write metrics file on error: %s", str(ex))
        sys.exit(1)
        
    # 3. Load + validate config
    logger.info("Loading config from: %s", args.config)
    if not os.path.exists(args.config):
        write_error(f"Config file not found: {args.config}", ver="unknown")
        
    try:
        with open(args.config, "r", encoding='utf-8') as cf:
            config_data = yaml.safe_load(cf)
    except Exception as e:
        write_error(f"Failed to parse config file: {str(e)}", ver="unknown")
        
    if not isinstance(config_data, dict):
        write_error("Config is not a valid YAML dictionary", ver="unknown")
        
    # Validate required keys
    required_keys = ["seed", "window", "version"]
    for key in required_keys:
        if key not in config_data:
            write_error(f"Config missing required key: {key}", ver=config_data.get("version", "unknown"))
            
    seed = config_data["seed"]
    window = config_data["window"]
    version = config_data["version"]
    
    logger.info("Config loaded + validated (seed=%s/window=%s/version=%s)", seed, window, version)
    
    # Set seed
    try:
        random.seed(seed)
        np.random.seed(seed)
        logger.info("Random seed set to %s", seed)
    except Exception as e:
        write_error(f"Failed to set random seed: {str(e)}", ver=version)
        
    # 4. Load + validate dataset
    logger.info("Loading dataset from: %s", args.input)
    if not os.path.exists(args.input):
        write_error(f"Missing input file: {args.input}", ver=version)
        
    if os.path.getsize(args.input) == 0:
        write_error("Empty file: input dataset is empty (0 bytes)", ver=version)
        
    try:
        df = pd.read_csv(args.input)
    except Exception as e:
        write_error(f"Invalid CSV format: {str(e)}", ver=version)
        
    if df.empty:
        write_error("Empty file: dataset contains no rows", ver=version)
        
    if "close" not in df.columns:
        write_error("Missing required column (close)", ver=version)
        
    rows_loaded = len(df)
    logger.info("Rows loaded: %d", rows_loaded)
    
    # 5. Signal Processing & Timing
    logger.info("Processing steps started: rolling mean and signal generation")
    process_start_time = time.perf_counter()
    
    try:
        # Compute rolling mean on close
        rolling_mean = df["close"].rolling(window=window).mean()
        
        # Handle the first window-1 rows: backward-fill to avoid NaNs and include all rows consistently
        rolling_mean = rolling_mean.bfill()
        
        # Generate signal: 1 if close > rolling_mean else 0
        signals = (df["close"] > rolling_mean).astype(int)
        
        # Calculate signal rate
        signal_rate = float(signals.mean())
        
        process_end_time = time.perf_counter()
        # Compute total latency of pipeline in milliseconds
        latency_ms = int(round((process_end_time - process_start_time) * 1000))
        
        # Ensure latency is at least 1ms to be realistic
        if latency_ms == 0:
            latency_ms = 1
            
        logger.info("Processing steps completed successfully.")
        
        # Success output preparation (exact keys required)
        # Rounded to 4 decimal places as per requirement (value: 0.4990)
        success_data = {
            "version": version,
            "rows_processed": rows_loaded,
            "metric": "signal_rate",
            "value": round(signal_rate, 4),
            "latency_ms": latency_ms,
            "seed": seed,
            "status": "success"
        }
        
        # Log metrics summary
        logger.info("Metrics summary: %s", json.dumps(success_data))
        
        # Write success metrics file
        out_dir = os.path.dirname(args.output)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            
        with open(args.output, "w", encoding='utf-8') as sf:
            json.dump(success_data, sf, indent=4)
            
        # Print final metrics JSON to stdout
        print(json.dumps(success_data))
        logger.info("Job end + status: success")
        
    except Exception as e:
        write_error(f"Processing failed: {str(e)}", ver=version)

if __name__ == "__main__":
    main()
