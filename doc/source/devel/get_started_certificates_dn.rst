
>>> import dataclasses

>>> from ftwpki.baselibs.zodb.certificates import DistinguishedName

>> dataclasses.fields(DistinguishedName)

>>> class A: pass

>>> a=A()


>>> dn = DistinguishedName(country_name="DE",  common_name="Test Name",locality_name="test location",parent=a)

>>> dn._parent() == a
True

>>> hasattr(a, "_p_changed")
True

>>> dn.organization_name = "Hamburg"

>>> hasattr(a, "_p_changed")
True

>>> dn.organization_name
'Hamburg'

>>> dn.country_name
'DE'

>>> dn.common_name
'Test Name'


>>> dn.locality_name
'test location'
