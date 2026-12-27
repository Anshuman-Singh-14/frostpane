"""Calls Windows' COM objects directly, so no other package is needed.

A COM object is a pointer to a table of functions. An interface says which function has which
place in that table, and is known by an id (a GUID).
"""

import ctypes
import uuid

QUERY_INTERFACE, RELEASE = 0, 2  # every COM object has these at the same places


def guid(text: str) -> ctypes.Array:
    return (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(text).bytes_le)


class ComObject:
    """Owns one pointer, and gives it back to Windows when Python no longer needs it."""

    def __init__(self, pointer: ctypes.c_void_p) -> None:
        self.pointer = pointer

    def call(self, place: int, *arguments) -> None:
        """Call the function at this place in the table. Raises OSError if it fails."""
        types = [type(argument) for argument in arguments]
        ctypes.WINFUNCTYPE(ctypes.HRESULT, *types)(place, "call")(self.pointer, *arguments)

    def make(self, place: int, *arguments) -> "ComObject":
        """Call a function whose last argument is where to put a new object."""
        made = ctypes.c_void_p()
        self.call(place, *arguments, ctypes.pointer(made))
        return ComObject(made)

    def as_interface(self, interface: str) -> "ComObject":
        return self.make(QUERY_INTERFACE, ctypes.pointer(guid(interface)))

    def __del__(self) -> None:
        if self.pointer:
            ctypes.WINFUNCTYPE(ctypes.c_ulong)(RELEASE, "Release")(self.pointer)
