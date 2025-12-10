# SpaceX Launches CLI

A command-line tool to fetch and analyze SpaceX launch data from the public SpaceX API.

## Features

- 🚀 Fetch the latest SpaceX launch
- 📅 View upcoming launches
- 📊 Display launch statistics and success rates
- 🔍 Browse all historical launches
- 🎯 Limit results with custom filters

## Installation

1. Clone or download this repository
2. Install dependencies:
```bash
pip3 install -r requirements.txt
```

3. Make the script executable (optional):
```bash
chmod +x spacex.py
```

## Usage

### Show the latest launch
```bash
python3 spacex.py --latest
# or simply
python3 spacex.py
```

### Show upcoming launches
```bash
python3 spacex.py --upcoming
```

### Show all launches
```bash
python3 spacex.py --all
```

### Show launch statistics
```bash
python3 spacex.py --stats
```

### Limit number of results
```bash
python3 spacex.py --upcoming --number 5
python3 spacex.py --all --number 10
```

### Combine statistics with all launches
```bash
python3 spacex.py --all --stats
```

## Command-Line Options

| Option | Short | Description |
|--------|-------|-------------|
| `--latest` | `-l` | Show the latest launch |
| `--upcoming` | `-u` | Show upcoming launches |
| `--all` | `-a` | Show all launches |
| `--stats` | `-s` | Show launch statistics |
| `--number N` | `-n N` | Limit results to N launches |
| `--help` | `-h` | Show help message |

## Examples

Get the 3 most recent upcoming launches:
```bash
python3 spacex.py -u -n 3
```

View overall launch statistics:
```bash
python3 spacex.py -s
```

Get latest launch information:
```bash
python3 spacex.py -l
```

## Data Source

This tool uses the [SpaceX API v4](https://github.com/r-spacex/SpaceX-API) - a public REST API for SpaceX launch, rocket, core, capsule, and landing pad data.

## Requirements

- Python 3.7+
- requests library (see requirements.txt)

## License

MIT License - Feel free to use and modify as needed!
