from abc import ABC, abstractmethod


class EstudianteLookupPort(ABC):
    """Puerto que el bounded context de 'lectura' usa para resolver un alias
    dentro de un aula, sin acoplarse directamente al repositorio de 'aulas'."""

    @abstractmethod
    def resolver_o_crear(self, aula_id: str, alias: str, grado: int | None) -> str:
        """Devuelve el estudiante_id, creando el registro si el alias no existía aún
        en esa aula. Lanza ApiError(AULA_NOT_FOUND) si el aula no existe."""
        raise NotImplementedError


class AulaLookupPort(ABC):
    """Puerto que el bounded context de 'lectura' usa para validar que un
    aula existe, sin acoplarse directamente al repositorio de 'aulas'."""

    @abstractmethod
    def existe(self, aula_id: str) -> bool:
        raise NotImplementedError
