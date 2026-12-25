# Security Policy

## Supported Versions

Security fixes are developed against the latest stable release of
DWD Rain Radar.

Users are encouraged to keep the integration up to date. Older
releases are not routinely maintained as separate release branches.

The minimum supported Home Assistant version is documented in
[hacs.json](hacs.json).

## Data Processing and Trust Boundary

DWD Rain Radar supports products from predefined official DWD HTTPS
endpoints. It validates the connection, bounds HTTP responses and
checks TAR and HDF5 structures before using radar values. Local cache
checksums associate HTTP validators with stored product revisions;
they are not digital signatures issued by the DWD.

HDF5 decoding uses h5py and its native HDF5 library within the Home
Assistant process. The integration's application-level checks do not
provide a hard limit on native memory allocations or CPU time.
Executor threads do not isolate native library failures from Home
Assistant. The integration is not a sandbox for arbitrary HDF5 files.

Do not place untrusted files in the integration's local cache. Keep
Home Assistant and the integration up to date using their supported
update mechanisms. The test workflow records the native HDF5 runtime
and build versions to support reproducible security investigations.

## Reporting a Vulnerability

Please report suspected security vulnerabilities privately through
GitHub's private vulnerability reporting feature:

[Report a vulnerability](https://github.com/Turavien/dwd_rainradar/security/advisories/new)

Do not disclose security vulnerabilities, exploit details, or
sensitive diagnostic information in public issues, discussions,
or pull requests.

If private vulnerability reporting is unavailable, please open an
issue requesting a private contact method without disclosing any
details of the vulnerability.

## Information to Include

Where applicable, please provide:

- The affected DWD Rain Radar version.
- The Home Assistant version and installation type.
- The Python version and operating system.
- A description of the vulnerability and its potential impact.
- Steps to reproduce the issue.
- Relevant, sanitized logs or diagnostic information.
- A suggested mitigation or fix, if available.

Please provide only the information necessary to investigate
the vulnerability.

Do not include credentials, access tokens, personal information,
precise geographic coordinates, private network details, or
unrelated Home Assistant configuration data.

## Coordinated Disclosure

Please allow the maintainer a reasonable opportunity to investigate
and address the reported vulnerability before publishing technical
details.

Confirmed vulnerabilities may be documented through GitHub Security
Advisories, including affected versions, mitigations, and available
fixes, as appropriate.

## Non-Security Issues

For ordinary bugs, compatibility problems, feature requests, or
documentation improvements, please use the public
[issue tracker](https://github.com/Turavien/dwd_rainradar/issues).
