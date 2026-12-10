>>> class A: pass

>>> a=A()

>>> from ftwpki.baselibs.zodb.certificates import SanEntries

>>> es = SanEntries(parent=a)

>>> hasattr(a, "_p_changed")
True

>>> es._parent() == a
True

>>> es
SanEntries(dns_names=[], ip_addresses=[], emails=[], uris=[])

>>> hasattr(a, "_p_changed")
True

>>> del a._p_changed

>>> hasattr(a, "_p_changed")
False

>>> es.dns_names.append("www.excample.org")

>>> hasattr(a, "_p_changed")
True

>>> es
SanEntries(dns_names=['www.excample.org'], ip_addresses=[], emails=[], uris=[])
