# Logo Clustering System

A robust solution for extracting and grouping company logos by visual similarity without using ML clustering algorithms.

## Installation

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

## Results

### Performance Metrics

- **Extraction Rate**: 97%+ of logos successfully extracted
- **Processing Speed**: ~4400 domains in 40 minutes
- **Groups Found**: Multiple groups with varying sizes

## Dependencies

- `pandas` - 2.2.3
- `requests` - 2.32.3
- `beautifulsoup4` - 4.14.2
- `Pillow` - 11.1.0
- `imagehash` - 4.3.2
- `numpy` - 2.2.2
- `opencv-python` - 4.11.0.86
- `tqdm` - 4.67.1
- `pyarrow` - 19.0.1
- `urllib3` - 2.3.0
