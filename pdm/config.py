"""Where every table, file and model lives.

All notebooks build names through this class, so switching catalog or schema
is a one-line change instead of a search and replace.
"""

import os
from dataclasses import dataclass

# "Will this machine fail within the next HORIZON_DAYS days?"
# Phase 4 uses it to build the label, phase 5 to keep the data splits honest.
HORIZON_DAYS = 7


@dataclass(frozen=True)
class Config:
    catalog: str = "workspace"  # the default catalog in Databricks Free Edition
    schema: str = "predictive_maintenance"

    def table(self, name: str) -> str:
        return f"{self.catalog}.{self.schema}.{name}"

    @property
    def model_name(self) -> str:
        return self.table("failure_risk")

    @property
    def volume(self) -> str:
        """Folder for raw files. PDM_VOLUME_ROOT is only set by local/run_local.py."""
        root = os.environ.get("PDM_VOLUME_ROOT", "/Volumes")
        return f"{root}/{self.catalog}/{self.schema}/landing"
