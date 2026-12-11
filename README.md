# adblocker-max-ai
Adblocker for universal use

## Gambling ad dataset

`adblock_dataset/` builds, validates, splits and audits a labelled dataset for detecting gambling ads
(banner images, text/DOM and hostnames). See [docs/dataset/README.md](docs/dataset/README.md) for usage and
[docs/dataset/RESEARCH.md](docs/dataset/RESEARCH.md) for the source research.

```bash
python -m unittest discover -s tests -t .
python -m adblock_dataset audit dataset/fixtures/records.jsonl --base-dir dataset/fixtures --with-split
```
