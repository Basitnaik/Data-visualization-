"""Custom errors shared by every part of the dashboard."""

class DashboardError(Exception):
    """Base class: catch this to handle any dashboard problem."""

class DataLoadError(DashboardError):
    """The file could not be found, read, or parsed."""

class EmptyDataError(DashboardError):
    """The file was read but contains no usable data."""