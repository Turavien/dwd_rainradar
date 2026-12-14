"""Dataset identifiers used to inspect storage properties."""

from .h5p import PropDCID

class DatasetID:
    def get_create_plist(self) -> PropDCID: ...
