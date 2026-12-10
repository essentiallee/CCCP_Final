"""Build a static publish directory without exposing research PDFs or raw records."""
from pathlib import Path
import shutil
from process_soho_data import process
ROOT = Path(__file__).resolve().parents[1]

def main():
    process(ROOT)
    destination = ROOT / 'dist'
    destination.mkdir(exist_ok=True)
    shutil.copy2(ROOT / 'index.html', destination / 'index.html')
    shutil.copytree(ROOT / 'src', destination / 'src', dirs_exist_ok=True)
    (destination / 'data/processed').mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / 'data/processed/evidence.json', destination / 'data/processed/evidence.json')
    shutil.copytree(ROOT / 'data/processed/map', destination / 'data/processed/map', dirs_exist_ok=True)
    shutil.copytree(ROOT / 'data/processed/presentation', destination / 'data/processed/presentation', dirs_exist_ok=True)
    (destination / '.nojekyll').touch()
    print(f'Website ready: {destination}')

if __name__ == '__main__':
    main()
