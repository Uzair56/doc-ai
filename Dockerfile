# Small official Python image.
FROM python:3.14-slim

# Install Tesseract for OCR, then delete the package lists to keep the image small.
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

# All following commands run in this folder.
WORKDIR /code

# Install the dependencies before copying the code, so Docker can reuse this slow step
# from its cache when only the code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the application code (no tests, data or scripts).
COPY app ./app

# Document the port and start the server. 0.0.0.0 makes it reachable from outside
# the container.
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]