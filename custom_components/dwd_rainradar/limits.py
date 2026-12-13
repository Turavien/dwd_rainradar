"""Resource limits for untrusted DWD product data."""

from .products import FileType, Product


# DE1200 contains 1,320,000 pixels per frame.
# RS and RV contain up to 25 four-byte precipitation rasters.
# Allow substantial headroom for HDF5 metadata and TAR overhead.
MAX_HDF5_BYTES = 16 * 1024 * 1024
MAX_TAR_BYTES = 192 * 1024 * 1024

# Bound the number and combined size of members in radar archives.
MAX_TAR_MEMBERS = 64
MAX_TAR_EXPANDED_BYTES = MAX_TAR_BYTES

# DWD directory listings are normally well below 100 KiB.
MAX_DIRECTORY_BYTES = 2 * 1024 * 1024


def product_size_limit(product: Product) -> int:
    """Return the maximum accepted payload size for a product."""
    if product.file_type is FileType.TAR:
        return MAX_TAR_BYTES

    return MAX_HDF5_BYTES
