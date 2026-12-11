"""Tools to build and audit a labelled gambling-ad dataset for the AI adblocker.

Everything in this package works offline on local files. The only module that
talks to the network is ``fetch``, and it only downloads pinned filter-list
files from an allowlisted host. Nothing here ever visits a candidate domain.
"""

__version__ = "0.1.0"
