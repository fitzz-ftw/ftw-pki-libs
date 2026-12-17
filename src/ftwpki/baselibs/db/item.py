# File: src/ftwpki/baselibs/db/item.py
# Author: Fitzz TeXnik Welt
# Email: FitzzTeXnikWelt@t-online.de
# License: LGPLv2 or above
"""
item
===============================


Modul item documentation
"""

import re
from abc import ABC, abstractmethod
from copy import deepcopy
from pathlib import Path
from typing import Any, Generic, TypeVar

# T = TypeVar("T")
# IndexMapping = dict[str, dict[str, str | set[str]]]
# WormSets = set[str] | frozenset[str]
# INDEX_PATTERN = re.compile(r":param index:\s*(?P<keys>[\w,]+)")

# def indices_summary_table(index_map: IndexMapping):
#     print_map = {}
#     for name, value in index_map.items():
#         if not value["trig"]:
#             print_map[name] = f"Class: {value['class']}"
#             continue
#         for idx in value["trig"]:
#             if idx not in print_map:
#                 print_map[idx] = []
#             print_map[idx].append(name)

#     table = "\n\n.. list-table:: Table of Indices\n"
#     table += "   :class: index-summary-table\n"
#     table += "   :widths: 20 60\n"
#     table += "   :header-rows: 1\n\n"
#     table += "   * - Index Name\n"
#     table += "     - Depends on\n"

#     for name, value in print_map.items():
#         if isinstance(value, list):
#             value.sort()
#             value = ", ".join(value)

#         table += f"   * - {name}\n"
#         table += f"     - {value}\n"

#     table += "\n\n"
#     return table

# class Catalogue:
#     def update(self,parent,type:str, value:Any):
#         ...

# CLASS - AbstractItem

# class AbstractItem(ABC, Generic[T]):
#     """
#         INDEX-AWARE OBJECT BASE.

#         - Implements auto-reporting to the assigned Catalogue.
#         - __setitem__ forces a sync. No silent data changes allowed.
#         - All properties declared will become indices in the provieded Catalogue.
#           The property name has to correspond with the key name used for it.
#           For additional or other named properties see: :attr:`_IDX_MAP`
#         - Do not bypass this class if you want your data to be searchable.
#     """

#     _TYPE: str = None # type: ignore
#     """
#     Class variable for the type identifier.
#     Can be explicitly overridden in subclasses
#     """
#     _IDX_MAP: IndexMapping = {"type": {"class": "IndexPersistentABC", "trig": set()}}
#     """
#     Maps index identifiers to target fields for synchronization.

#     Keys:
#         The name of the key in self or setter. (self["create_date"]).

#     Values:
#         A set of names of posible indeces which should be updated
#         if key changes. ("create_date":{"start_date",})

#     """

#     __slots__ = ["pk","index_manager", "_payload", "__weakref__"]

#     def __init_subclass__(cls, **kwargs) -> None:
#         """
#         Initializes the subclass and aggregates Read-Only fields.

#         This method merges the RO_FIELDS of the parent class with the ones
#         defined in the current subclass to ensure a complete inheritance chain.

#         :param kwargs: Arbitrary keyword arguments.
#         """
#         parent_worm: WormSets = getattr(super(), "_WORM_FIELDS", set())
#         local_worm: WormSets = cls.__dict__.get("_WORM_FIELDS", set())
#         cls._WORM_FIELDS = frozenset(parent_worm.union(local_worm))
#         if not hasattr(cls, "__slots__"):
#             cls.__slots__ = []
#         if "_TYPE" not in cls.__dict__:
#             cls._TYPE = cls.__name__
#         if not hasattr(cls,"_IDX_MAP"):
#             cls._IDX_MAP = {}
#         idx_map = deepcopy(cls._IDX_MAP)
#         for name, attr in cls.__dict__.items():
#             if isinstance(attr, property):
#                 doc: str = attr.__doc__ if attr.__doc__ else ""
#                 regmatch = INDEX_PATTERN.search(doc)
#                 if regmatch:
#                     cls._idx_new_mapbuild(
#                         name=name, idx_map=idx_map, depkeys=regmatch.group("keys").split(",")
#                     )
                
#         cls._IDX_MAP = idx_map
#         cls._add_index_summary()

#     @classmethod
#     def _idx_new_mapbuild(cls,
#                           idx_map:dict[str,dict[str, set[str]|str]], 
#                           name:str, 
#                           depkeys:list[str]):
#         for key in depkeys:
#             if key not in idx_map:
#                 idx_map[key] = {}
#             if "class" not in idx_map[key]:
#                 idx_map[key]["class"] = cls.__name__ # type: ignore
#             if "trig" not in idx_map[key]:
#                 idx_map[key]["trig"] = set() # type: ignore
#             idx_map[key]["trig"].add(name) # type: ignore

#     @classmethod
#     def _add_index_summary(cls):
#         if not cls.__doc__ or ":meta indices_summary:" not in cls.__doc__:
#             return
#         cls.__doc__ = cls.__doc__.replace(":meta indices_summary:", 
#                                           indices_summary_table(cls._IDX_MAP))

#     def __init__(self, index_manager: "Catalogue", load: T, **kwargs) -> None:
#         """
#         Initializes the object.

#         :param index_manager: The responsible manager.
#         """
#         # Needed because of the bad implementation of Persistent.
#         if self.__class__ is AbstractItem:
#             raise TypeError("Cannot instantiate AbstractItem directly")
#         self.pk:Any=None
#         """The BTree key. Once written immutable."""

#         self.index_manager: Catalogue = index_manager
#         """Index manager which provides the automatic indeces."""

#         self._payload: T = load
#         """Key value pairs with data."""

#         self.index_manager.update(self, "type", self.type)

#     @property
#     def type(self) -> str:
#         """
#         Returns the type identifier for this object.
#         Used by the Catalogue for rapid collection filtering.
#         """
#         return self._TYPE

#     def __repr__(self) -> str:
#         return f"{self.__class__.__name__}(type: {self.type} length: {len(self)})"

#     def __setattr__(self, name, value) -> None:
#         """
#         Sets an attribute on the object.

#         The :attr:`pk` attribute is immutable once assigned to ensure data integrity
#         in collections. To change the PK (e.g., during a BTree type
#         migration), the existing :attr:`pk` must be explicitly deleted using
#         :code:`del obj.pk` first.

#         See the migration documentation for details on BTree type transitions.

#         :raises AttributeError: If an attempt is made to overwrite an existing :attr:`pk`.
#         """
#         if name == 'pk':
#             if getattr(self, 'pk', None) is not None:
#                 raise AttributeError("PK is immutable and cannot be changed.")
        
#         super().__setattr__(name, value)

#     @abstractmethod
#     def __len__(self) -> int:
#         """
#         Returns the length of the payload.

#         :returns: The length of the Object. 
#         """
#         pass

#     def rebuild_all_indexes(self):
#         """
#         Scans class properties and forces an update in the index manager.
#         """
#         self.index_manager.update(self, "type", self.type)
#         for name in dir(self.__class__):
#             attr = getattr(self.__class__, name)
#             if isinstance(attr, property):
#                 value = getattr(self, name)
#                 self.index_manager.update(self, name, value)

#     def get_indices(self)->set[str]:
#         return set(self._IDX_MAP)

#     def _update_idx(self, key_name:str) -> None:
#         """
#         Invoke an index update on catalogue.

#         :param key_name: The key of _IDX_MAP for which the updates should
#             bee processed.
#         """

#         for idx in self._IDX_MAP.get(key_name,[]):
#             value = getattr(self, idx)
#             self.index_manager.update(self, key_name, value)

#     def _set_parent(self, parent:Any)->None:
#         raise NotImplementedError

# !CLASS - AbstractItem

# Hier den Code einfügen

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
        "item.rst",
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
