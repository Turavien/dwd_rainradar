# Local h5py type declarations

These intentionally limited stubs describe the read-only API used by
`custom_components/dwd_rainradar/parser.py`. They replace h5py-stubs 0.1.2
for this repository's mypy checks because that package does not describe
several of the required high- and low-level interfaces. They are not a
complete general-purpose h5py stub package and are not imported at runtime.
The runtime library remains the version pinned in the integration manifest.

References for the declared interfaces:

- https://docs.h5py.org/en/stable/high/group.html
- https://docs.h5py.org/en/stable/high/dataset.html
- https://docs.h5py.org/en/stable/high/file.html
- https://docs.h5py.org/en/stable/high/attr.html
- https://api.h5py.org/h5a.html
- https://api.h5py.org/h5d.html
- https://api.h5py.org/h5p.html
- https://api.h5py.org/h5s.html
- https://api.h5py.org/h5t.html
- https://api.h5py.org/h5z.html

Keep these declarations aligned with the actual supported h5py version
when updating the dependency or using additional APIs. Unknown attribute
and pixel values are deliberately typed as `object` and must be validated
by the parser before use.
