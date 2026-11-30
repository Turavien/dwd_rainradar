# DWD Open Data radar samples

Source: Deutscher Wetterdienst (DWD), [radar products](https://opendata.dwd.de/weather/radar/). These four original payloads from 28 November 2026 UTC have only been gzip-compressed for storage. SHA-256 below identifies the decompressed bytes. The tests and benchmark run offline. [DWD terms of use](https://www.dwd.de/DE/service/copyright/copyright_node.html)

| Product | Run (UTC) | Source under /weather/radar/ | SHA-256 |
| --- | --- | --- | --- |
| RW | 22:30 | radolan/rw/raa01-rw_10000-latest-dwd---bin.hdf5 | 93834e9efe7c296790004c077d588e487d1e7c59995acc1aec3894aa7273a215 |
| RS | 22:55 | composite/rs/composite_rs_LATEST.tar | 9384862eb8712b8223cb1c45499b4d28a4ce5439a2f309f117acb8c81c5bbba9 |
| RV | 22:55 | composite/rv/composite_rv_LATEST.tar | 413f543894d51ca536d2c84f55ecef7ccb916eda8fadca2e8736b09bbf1f86fc |
| HymecNG | 22:55 | composite/hymecng/composite_HymecNG_LATEST_000-hd5 | 9e9451c4614f8830bf0ef22081f768306442e50cdcd24fad956b04fb4f874eb3 |

The grid has 1200 rows and 1100 columns at 1000 m spacing. RW, RS and RV use ACRR with their published gain and offset. HymecNG uses CLASS. RV frames cover five minutes, RW and RS one hour. HymecNG is an instantaneous analysis. Both forecast TARs contain 25 frames from a single analysis, including lead zero. The pinned cell readings cover a numeric return, an undetect marker and nodata for each product.

## Raspberry Pi 4 reference measurement

The 3.3.1 decoder before frame-by-frame TAR processing was measured on 29 November 2026 on a Raspberry Pi 4 Model B (aarch64) running Home Assistant 2026.11.3, Python 3.14.6 and h5py 3.16.0. The local DEV and MIN instances were running. Each row gives medians from three fresh processes using the four files above. The full payload was in memory before timing began.

| Product | Grid cells | Decode (ms) | Peak RSS growth (MiB) | Peak process RSS (MiB) | Python allocation peak (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| RW | 1 | 71 | 6.6 | 144.7 | 0.01 |
| RS | 1 | 1118 | 12.4 | 154.5 | 1.48 |
| RV | 1 | 1027 | 9.9 | 150.5 | 1.10 |
| HymecNG | 1 | 61 | 5.4 | 143.6 | 0.01 |
| RW | 13 | 68 | 6.6 | 144.8 | 0.01 |
| RS | 13 | 1124 | 12.4 | 154.5 | 1.48 |
| RV | 13 | 1027 | 9.9 | 150.5 | 1.10 |
| HymecNG | 13 | 63 | 5.5 | 143.6 | 0.01 |

Peak RSS growth is the increase over the process high-water mark recorded immediately before decoding. Peak process RSS includes Python, Home Assistant and native libraries. Python allocations were sampled in a separate warm pass with tracemalloc. Download, persistence and rolling sums are outside the timed interval.

## TAR reader comparison

On the same Pi 4, the full-archive reader and the revised 3.3.1 decoder were run on the same inputs for 13 cells. Each number below is the median of three fresh processes per reader and product. The runs alternated between readers. Both HA instances were running. The second publication, from 29 November 2026 at 12:10 UTC, has 25 frames per archive, like the checked-in reference. It was kept outside the repository. The archive sizes below are the original DWD TAR sizes before gzip packaging.

| Publication (UTC) | Product | TAR (MiB) | Decoder | Decode (ms) | Python allocation peak (MiB) | Process RSS peak (MiB) | RSS peak growth (MiB) |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| 28 Nov 22:55 | RS | 1.29 | Full archive | 1133 | 1.48 | 154.5 | 12.4 |
| 28 Nov 22:55 | RS | 1.29 | Frame by frame | 1128 | 0.29 | 152.9 | 11.0 |
| 28 Nov 22:55 | RV | 0.90 | Full archive | 1040 | 1.10 | 150.5 | 9.9 |
| 28 Nov 22:55 | RV | 0.90 | Frame by frame | 1052 | 0.29 | 149.4 | 9.0 |
| 29 Nov 12:10 | RS | 7.19 | Full archive | 1109 | 7.31 | 166.2 | 0.5 |
| 29 Nov 12:10 | RS | 7.19 | Frame by frame | 1129 | 0.76 | 165.7 | 0.0 |
| 29 Nov 12:10 | RV | 4.11 | Full archive | 1059 | 4.23 | 157.7 | 4.3 |
| 29 Nov 12:10 | RV | 4.11 | Frame by frame | 1068 | 0.51 | 153.5 | 0.3 |

The profile starts with the complete TAR in memory. The revised reader releases each HDF5 frame as the decoder advances. Python allocation measurements use a separate traced pass. Absolute process RSS includes the interpreter and native libraries, and its high-water mark can already have risen while loading the sample.

SHA-256 of the second publication's original TAR bytes:

* RS: `57f2340222d5818530e3b7c890a2252d0dbffa635ff495f629064a8783e78ac9`
* RV: `59dd029a08c67ec6ac38944d189da3269e110dd73c825096bd93c0e35d38a4e8`
