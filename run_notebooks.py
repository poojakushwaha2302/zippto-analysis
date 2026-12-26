"""Execute every notebook in order, saving each only after it completes successfully."""
from pathlib import Path

import os

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parent / 'Notebooks'


def main():
    os.environ["MPLBACKEND"] = "module://matplotlib_inline.backend_inline"
    for path in sorted(ROOT.glob('0[1-4]_*.ipynb')):
        print('Running', path.name, flush=True)
        book = nbformat.read(path, as_version=4)
        NotebookClient(book, kernel_name='python3', timeout=300,
                       resources={'metadata': {'path': str(ROOT)}}).execute()
        nbformat.validate(book)
        nbformat.write(book, path)


if __name__ == '__main__':
    main()
