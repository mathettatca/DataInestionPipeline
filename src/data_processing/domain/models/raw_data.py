from dataclasses import dataclass

import pandas as pd


@dataclass
class RawData:
    file_id: str
    dataframe: pd.DataFrame
