# File: src/fitzzftw/knowlage_db/attachments.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
attachments
===============================


Modul attachments documentation
"""

import base64
import functools
import io
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from PIL import Image


def printer(cls, meth, args, kwargs):
    """
    Dummy print utility for tracing decorator calls.

    :param cls: Class name.
    :param meth: Method name.
    :param args: Positional arguments tuple.
    :param kwargs: Keyword arguments dictionary.
    :returns: Always returns True.
    """
    # print("Running->:",*fname, flush=True)
    return True


def runprint(func):
    """
    Decorator that wraps functions with execution tracing via the printer helper.

    :param func: The target function or method to wrap.
    :returns: The wrapped wrapper function.
    """
    qualname: list[str] = func.__qualname__.split(".")
    if len(qualname) <= 1:
        qualname.insert(0, "Function")

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        """
        Wraps the funktion to print it.
        """
        assert printer(qualname[0], qualname[1], args[1:], kwargs)
        return func(*args, **kwargs)

    return wrapper


class FilesReadInABC(ABC):
    """
    Abstract base class providing only the absolute essentials for
    database attachment ingestion.
    """

    #SECTION - Properties
    @property
    @abstractmethod
    def base64_data(self) -> str:
        """
        The binary file data encoded as a Base64 string **(ro)**.
        """

    @property
    @abstractmethod
    def content_type(self) -> str:
        """
        The resolved file MIME type **(ro)**.
        """
        pass

    @property
    @abstractmethod
    def data(self) -> bytes:
        """
        The raw binary data bytes of the attachment **(ro)**.
        """
        pass

    @property
    @abstractmethod
    def filename(self) -> Path:
        """
        The complete filename with the validated extension **(ro)**.
        """
        pass

    # !SECTION - Properties


# SECTION - AttachedFile
class AttachedFile:
    """
    Represents an individual database attachment with metadata and payload handling.
    """

    __slots__ = [
        "_filename",
        "_content_type",
        "_data",
        "_revpos",
        "_digest",
        "_length",
    ]

    def __init__(self, addfile: FilesReadInABC | None = None) -> None:
        """
        Initializes an AttachedFile instance.

        :param addfile: Optional file read-in source object to populate the attachment.
        """
        self._filename: str = ""
        self._content_type: str = ""
        self._data = b""
        self._revpos: int = 0
        self._digest: str = ""
        self._length: int = -1
        if addfile is not None:
            self.add_file(addfile=addfile)

    #SECTION - Properties
    @property
    @runprint
    def base64_data(self) -> str:
        """
        The binary file data encoded as a Base64 string **(ro)**.
        
        """
        if not self._data:
            bdata: bytes = b""
        else:
            bdata = self._data
        return base64.b64encode(bdata).decode("utf-8")

    @property
    @runprint
    def content_type(self) -> str:
        """Automatically detects the MIME type based on the filename extension."""
        return self._content_type

    @property
    @runprint
    def data(self) -> bytes:
        """
        The raw binary data bytes of the attachment **(ro)**.
        """
        return self._data

    @property
    @runprint
    def filename(self):
        """
        The filename string of the attachment **(ro)**.
        """
        return self._filename

    @property
    @runprint
    def image(self):
        """
        A PIL Image object if the attachment is recognized as an image **(ro)**.
        """
        if not self.is_image:
            raise ValueError(
                f"Attachment {self._filename} is not an image (content_type: {self.content_type})"
            )
        if self._data is None:
            raise ValueError(f"No data for attachment {self._filename}")
        img = Image.open(io.BytesIO(self.data))  # type: ignore
        # Wenn es sich um JPEG handelt und das Bild Transparenz hat (RGBA/LA),
        # muss es für das Speichern nach RGB konvertiert werden.
        if self.content_type == "image/jpeg" and img.mode in ("RGBA", "LA", "P"):
            if img.mode == "P":
                img = img.convert("RGBA")
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "RGBA":
                background.paste(img, mask=img.split()[3])
            else:
                background.paste(img)
            return background
        return img

    @property
    @runprint
    def is_guilty(self) -> bool:
        """
        Flag indicating whether the attachment contains data or a valid digest **(ro)**.
        """
        return len(self._data) > 0 or len(self._digest) > 0

    @property
    @runprint
    def is_image(self):
        """
        Flag indicating whether the attachment content type represents an image **(ro)**.
        """
        main, _ = self._content_type.split("/", 1)
        if main == "image":
            return True
        return False

    # !SECTION - Properties

    #SECTION - public Methodes
    @runprint
    def add_file(self, addfile: FilesReadInABC) -> None:
        """
        Populates the attachment attributes from a file read-in source object.

        :param addfile: The file read-in source object.
        """
        self._filename: str = addfile.filename.name
        self._content_type: str = addfile.content_type
        self._data: bytes = addfile.data
        self._revpos: int = 0
        self._digest: str = ""
        self._length: int = -1

    @runprint
    def to_dict(self, base64: bool = True) -> dict[str, dict[str, str | bytes | int]]:
        """
        Generates the dictionary structure required for the CouchDB _attachments block.

        :param base64: Whether to encode the file content in Base64 format.
        :returns: Dictionary representing the attachment block.
        """
        ret: dict[str, dict[str, str | bytes | int]] = {}
        if base64:
            data = self.base64_data
        else:
            data = self.data
        if len(self._data) > 0:
            ret = {
                self._filename: {
                    "content_type": self.content_type,
                    "data": data,
                },
            }
        else:
            ret = {
                self._filename: {
                    "content_type": self.content_type,
                    "revpos": self._revpos,
                    "digest": self._digest,
                    "length": self._length,
                    "stub": True,
                },
            }
        return ret

    # !SECTION - public Methodes

    #SECTION - Classmethodes
    @classmethod
    @runprint
    def from_dict(cls, datadict: dict):
        """
        Creates an AttachedFile instance from a dictionary definition.

        :param datadict: Dictionary containing attachment metadata and properties.
        :returns: An initialized AttachedFile instance.
        """
        instance = cls()
        for key, value in datadict.items():
            try:
                instance._filename = key
                instance._content_type = value["content_type"]
                instance._revpos = value["revpos"]
                instance._digest = value["digest"]
                instance._length = value["length"]
            except KeyError:
                instance._content_type = ""
                instance._data = b""
                instance._revpos = 0
                instance._digest = ""
                instance._length = -1

        return instance

    # !SECTION - Classmethodes

    #SECTION - Dundermethods
    def __repr__(self) -> str:
        """
        Return a string representation with the filename and digest status.

        :returns: Summary string containing the filename and digest or ``"new"``.
        """
        digest = self._digest if self._digest else "new"
        return f"{self.__class__.__name__}('{self._filename}', digest: '{digest}')"

    # !SECTION - Dundermethods


# !SECTION - AttachedFile


# SECTION - AttachedFiles
class AttachedFiles:
    """
    Manages a collection of attached files and associated metadata.
    """

    __slots__ = ["_attachments", "_attachmeta"]

    def __init__(self) -> None:
        """
        Initializes an AttachedFiles container instance.
        """
        self._attachments: dict[str, AttachedFile] = {}
        self._attachmeta: dict[str, dict] = {}

    #SECTION - Properties
    @property
    @runprint
    def attached_files(self) -> dict[str, AttachedFile]:
        """
        Dictionary mapping filenames to AttachedFile instances **(ro)**.
        """
        return self._attachments

    @property
    @runprint
    def attached_metadata(self) -> dict[str, dict[Any, Any]]:
        """
        Dictionary containing metadata associated with the attached files **(ro)**.
        """
        return self._attachmeta

    @property
    @runprint
    def filenames_attached(self):
        """
        Set of all attached filenames **(ro)**.
        """
        return set(self._attachments.keys())

    # !SECTION - Properties

    # SECTION - public Methodes
    @runprint
    def add_file(self, addfile: FilesReadInABC):
        """
        Adds a file to the container collection and handles metadata extraction.

        :param addfile: The file read-in source object to add.
        """
        filename = addfile.filename.name
        self._attachmeta[filename] = {}
        afile = AttachedFile(addfile=addfile)
        if afile.content_type == "none/none":
            self._attachmeta[filename] = {"description": "War nicht im 'takeout'"}
        else:
            self._attachmeta[filename] = {}
            self._attachments[filename] = afile

    @runprint
    def get_file(self, key: str, default: Any = None):
        """
        Retrieves a specific AttachedFile instance by its filename key.

        :param key: Filename key of the attachment.
        :param default: Default value to return if the key is not found.
        :returns: The AttachedFile instance or the default value.
        """
        return self._attachments.get(key, default)

    @runprint
    def get_metadata(self, key: str, default: Any = None):
        """
        Retrieves metadata associated with a specific file key.

        :param key: Filename key for the metadata.
        :param default: Default value to return if the key is not found.
        :returns: The metadata dictionary or the default value.
        """
        return self._attachmeta.get(key, default)

    @runprint
    def to_dict(self):
        """
        Generates a combined dictionary representation of attachments and metadata.

        :returns: Dictionary structured for database persistence.
        """
        ret: dict[str, dict[str, Any]] = {}
        if self._attachments:
            ret["_attachments"] = {}
            for value in self._attachments.values():
                ret["_attachments"].update(value.to_dict())
        if self._attachmeta:
            ret["attachmeta"] = {}
            for key, value in self._attachmeta.items():
                ret["attachmeta"][key] = value
        return ret

    # !SECTION - public Methodes

    #SECTION - Classmethodes
    @classmethod
    @runprint
    def from_dict(cls, datadict: dict):
        """
        Creates an AttachedFiles container instance from a dictionary.

        :param datadict: Dictionary containing _attachments and attachmeta sections.
        :returns: An initialized AttachedFiles instance.
        """
        instance = cls()
        instance._attachmeta = datadict.get("attachmeta", {})
        for key, value in datadict["_attachments"].items():
            instance._attachments[key] = AttachedFile.from_dict({key: value})
        return instance

    # !SECTION - Classmethodes

    #SECTION - Dundermethodes
    @runprint
    def __bool__(self):
        """
        Evaluates to True if the container holds any attachments or metadata.
        """
        return len(self._attachments) > 0 or len(self._attachmeta) > 0

    # SECTION - Dundermethods
    def __repr__(self) -> str:
        """
        Return a string representation with counts of attachments and metadata entries.

        :returns: Summary string showing attachment and metadata counts.
        """
        return " ".join(
            [
                f"{self.__class__.__name__}(files: {len(self._attachments)},",
                f"metadata: {len(self._attachmeta)})",
            ]
        )

    # SECTION - Dundermethodes

    # !SECTION - Dundermethods


# !SECTION - AttachedFiles


if __name__ == "__main__": # pragma: no cover
    from doctest import FAIL_FAST, testfile
    
    be_verbose = False
    be_verbose = True
    option_flags = 0
    option_flags = FAIL_FAST
    test_sum = 0
    test_failed = 0
    passed_files = 0
    # Pfad zu den dokumentierenden Tests
    testfiles_dir = Path(__file__).parents[3] / "doc/source/devel"
    test_files = [
        "attachments.rst",
    ]
    for file in test_files:
        test_file = testfiles_dir / file
        if test_file.exists():
            print(f"--- Running Doctest for {test_file.name} ---")
            doctestresult = testfile(
                str(test_file),
                module_relative=False,
                verbose=be_verbose,
                optionflags=option_flags,
            )
            test_failed += doctestresult.failed
            test_sum += doctestresult.attempted
            if doctestresult.failed > 0 and option_flags & FAIL_FAST:
                print(f"Doctest result for {test_file.name}: {doctestresult}")
                print(f"\nKeep going! You already passed {passed_files} files "
                  f"with {test_sum} tests before this hit.")                
                break  # Stop on first failure if FAIL_FAST is set
            passed_files += 1
        else:
            print(f"⚠️ Warning: Test file {test_file.name} not found.")
    if test_failed == 0:
        print(f"\nDocTests passed without errors, {test_sum} tests.")
    else:
        if not option_flags & FAIL_FAST:
            print(f"\nDocTests failed: {test_failed} tests out of {test_sum}.")
