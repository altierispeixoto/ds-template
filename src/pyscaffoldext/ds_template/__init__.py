from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("ds-template")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "unknown"
finally:
    del version, PackageNotFoundError
