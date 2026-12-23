from dataclasses import dataclass
 

@dataclass(frozen=True, slots=True)
class SystemInfo:
    application: str
    version: str
    api_version: str
    status: str