"""Código compartilhado entre simulador, borda e nuvem."""

from .registers import (
    FaultCode,
    InverterReading,
    InverterStatus,
    decode,
    encode,
)

__all__ = ["FaultCode", "InverterReading", "InverterStatus", "decode", "encode"]
