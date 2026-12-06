"""Read packaged data from a source checkout or the portable zip application."""
from pathlib import Path

def read_bytes(name):
    # All callers use fixed internal names, never user-supplied paths.
    path=Path(__file__).with_name(name) if '/' not in name else Path(__file__).parent.joinpath(*name.split('/'))
    if path.is_file(): return path.read_bytes()
    loader=__loader__
    if loader is not None and hasattr(loader,'get_data'):
        return loader.get_data(str(path))
    raise FileNotFoundError(str(path))

def read_text(name): return read_bytes(name).decode('utf-8')
