# MetaStackerBandit - MLOps Batch Job Trading Signal Pipeline

A reproducible, observable, and deployment-ready MLOps batch processing pipeline built in Python. This project computes a rolling mean on financial historical market data (OHLCV) and generates binary trading signals.

## Project Structure
* `run.py`: Main batch job runner script containing validation, logic, metrics generation, and logging.
* `config.yaml`: YAML configuration defining execution settings (version, rolling window, seed).
* `data.csv`: Provided dataset containing 10,000 rows of OHLCV data.
* `requirements.txt`: Dependencies needed for local execution.
* `Dockerfile`: Configuration for building the containerized environment.
* `README.md`: Setup, build, run, and design instructions.

## Key Features & Reproducibility Design
1. **Determinism**: The random seed from `config.yaml` is set for Python and NumPy's random number generators.
2. **NaN Handling**: To match the target `signal_rate` of `0.4990`, the initial `window - 1` rows (which have NaN values due to the rolling window) are backward-filled (`bfill()`). This ensures a consistent calculation across all 10,000 rows.
3. **Observability**: Structured logs are written to a user-provided log file and `stderr`. Machine-readable success or error metrics are written to JSON and printed to `stdout` for downstream integration.
4. **Containerized Execution:** The project includes a Docker configuration to ensure consistent execution across different environments, reducing dependency and version-related issues.
---

## Local Run Instructions

### 1. Installation
Ensure you have Python 3.9+ installed. Install the package dependencies using:
```bash
pip install -r requirements.txt
```

### 2. Execution
Run the batch job using the CLI:
```bash
python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log
```

---

## Docker Build & Run Commands

You can build and run the pipeline inside a container using exactly the commands below.

### 1. Build the Docker Image
```bash
docker build -t mlops-task .
```

### 2. Run the Container
```bash
docker run --rm mlops-task
```

Running the container will:
* Read the bundled `data.csv` and `config.yaml`.
* Generate `metrics.json` and `run.log` inside the container.
* Print the final metrics JSON to `stdout`.
* Exit with code `0` on success and non-zero on failure.

---

## Example metrics.json

### Successful Run
```json
{
    "version": "v1",
    "rows_processed": 10000,
    "metric": "signal_rate",
    "value": 0.499,
    "latency_ms": 127,
    "seed": 42,
    "status": "success"
}
```

### Failed Run
```json
{
    "version": "v1",
    "status": "error",
    "error_message": "Missing required column (close)"
}
```
