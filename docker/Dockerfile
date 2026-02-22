FROM python:3.11-slim

WORKDIR /app

# Install minimal dependencies
RUN pip install --no-cache-dir \
    cryptography>=42.0.0 \
    numpy>=1.24.0 \
    scipy>=1.11.0

# Copy application code
COPY src/ /app/src/
COPY benchmarks/ /app/benchmarks/

# Create results directory
RUN mkdir -p /app/results

# Default entrypoint runs the benchmark
ENTRYPOINT ["python", "/app/benchmarks/run_benchmark.py"]
CMD ["--mode", "full", "--iterations", "20"]
