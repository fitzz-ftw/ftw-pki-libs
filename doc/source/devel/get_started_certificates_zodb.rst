The Basemodule
===============


.. .. feature:: Create a collection of Objects with a catalogue.

..    .. scenario:: Setting up the collection.

..        .. given:: A :external+zodb:class:`ZODB.DB`, an object database.

            For demonstration we take a memory based database.

            >>> import ZODB
            >>> db = ZODB.DB(None)

            Created, let open it and get its root.

            >>> connection = db.open()
            >>> root = connection.root

..        .. when:: Create the collection

            >>> from ftwpki.baselibs.zodb.certificates import CertificateCollection


            >>> from BTrees._UOBTree import UOBTree as BTree

            >>> collect = CertificateCollection(BTree())

            >>> collect._p_changed, bool(collect._p_oid)
            (False, False)

        
..       .. then:: You have an empty collection without content and catalogue

            >>> collect
            <CertificateCollection type='UOBTree' items=0 catalogs=0>

..    .. scenario:: Store a collection in database.
..        :id: add_coll

..        .. given:: A open database and a collection.

..        .. when:: Storing a collection in database

            >>> root.testcollection = collect

..        .. then:: The collection can be accessed through ``root``.

            >>> root.testcollection == collect
            True

            >>> root.testcollection
            <CertificateCollection type='UOBTree' items=0 catalogs=0>

            >>> collect._p_changed, bool(collect._p_oid)
            (False, False)



.. .. feature:: Fill a collections with items.

..    .. scenario:: First item

..        .. given:: :scenario:`An assigned collection <add_coll>`

..        .. when:: Create your first Item for the collection

            >>> from ftwpki.baselibs.zodb.certificates import CertificatePersistent
            >>> from ftwpki.baselibs.zodb.certificates import CertificateCatalogue
            >>> from ftwpki.baselibs.zodb.certificates import CertificateEntry
           

            >>> idx_man = CertificateCatalogue(collect,"main")

            >>> collect.add_catalogue(idx_man)

            >>> certentry={"parent":None, 'serial_number': "1", 'cert_type':"Server", 'status': "V", 'not_before':None,'not_after':None}

            >>> item1 = CertificatePersistent(idx_man,CertificateEntry(**certentry),None)

            >>> a = id(item1)

            key='text' cls._IDX_MAP={'type': set(), 'text': {'article'}}

            >>> item1._IDX_MAP #doctest: +NORMALIZE_WHITESPACE
            {'type': {'class': 'IndexPersistentABC', 'trig': set()}, 
             'status': {'class': 'CertificatePersistent', 'trig': {'status'}}, 
             'not_after': {'class': 'CertificatePersistent', 'trig': {'not_after'}}, 
             'not_before': {'class': 'CertificatePersistent', 'trig': {'not_before'}}, 
             'common_name': {'class': 'CertificatePersistent', 'trig': {'common_name'}}, 
             'country_name': {'class': 'CertificatePersistent', 'trig': {'country_name'}}, 
             'email': {'class': 'CertificatePersistent', 'trig': {'email'}}, 
             'state_or_province_name': {'class': 'CertificatePersistent', 'trig': {'state_or_province_name'}}, 
             'locality_name': {'class': 'CertificatePersistent', 'trig': {'locality_name'}}, 
             'organization_name': {'class': 'CertificatePersistent', 'trig': {'organization_name'}}, 
             'organizational_unit_name': {'class': 'CertificatePersistent', 'trig': {'organizational_unit_name'}}}

            >>> collect
            <CertificateCollection type='UOBTree' items=0 catalogs=1>

            >>> collect._p_oid is None
            True

            >>> collect._p_changed
            False
 
        >>> from persistent import Persistent


            >>> isinstance(item1, Persistent)
            True

            >>> isinstance(item1._payload, Persistent)
            False

            >>> item1._payload._parent()
            CertificatePersistent(type: Certificate length: 1)

            >>> collect.add(item1)

            getattr(ob, '_p_oid', getattr(ob, 'oid', None))=None

            >>> item1._payload._parent()
            CertificatePersistent(type: Certificate length: 1)

            <CertificateCollection type='UOBTree' items=1 catalogs=0>

            >>> isinstance(item1._payload, Persistent)
            False



            >> for item in collect.__class__.__mro__: print(item) 

            >>> isinstance(collect, Persistent)
            True

            >>> 

            >>> item1._payload._parent()._p_oid is None
            True


            >>> collect
            <CertificateCollection type='UOBTree' items=1 catalogs=1>


            >>> import transaction

            >>> transaction.commit()

            >>> certentry["serial_number"]='2'


            >>> item2 = CertificatePersistent(idx_man,CertificateEntry(**certentry),None)

            >>> item2._IDX_MAP #doctest: +NORMALIZE_WHITESPACE
            {'type': {'class': 'IndexPersistentABC', 'trig': set()}, 
             'status': {'class': 'CertificatePersistent', 'trig': {'status'}}, 
             'not_after': {'class': 'CertificatePersistent', 'trig': {'not_after'}}, 
             'not_before': {'class': 'CertificatePersistent', 'trig': {'not_before'}}, 
             'common_name': {'class': 'CertificatePersistent', 'trig': {'common_name'}}, 
             'country_name': {'class': 'CertificatePersistent', 'trig': {'country_name'}}, 
             'email': {'class': 'CertificatePersistent', 'trig': {'email'}}, 
             'state_or_province_name': {'class': 'CertificatePersistent', 'trig': {'state_or_province_name'}}, 
             'locality_name': {'class': 'CertificatePersistent', 'trig': {'locality_name'}}, 
             'organization_name': {'class': 'CertificatePersistent', 'trig': {'organization_name'}}, 
             'organizational_unit_name': {'class': 'CertificatePersistent', 'trig': {'organizational_unit_name'}}}


            >>> item2._p_changed, bool(item2._p_oid) #doctest: +SKIP
            (False, False)

            >>> item1._p_changed, bool(item1._p_oid) #doctest: +SKIP
            (False, False)


            >>> collect
            <CertificateCollection type='UOBTree' items=1 catalogs=1>

            >>> collect.add_catalogue(idx_man)

            >>> del item1

            >>> collect.get(1)
            CertificatePersistent(type: Certificate length: 1)

            >>> new_item = collect.get(1)

            >>> i=id(new_item) 

            >>> a is i
            False

            >>> type(new_item._payload._parent()) #doctest: +ELLIPSIS
            <class 'ftwpki.baselibs.zodb.certificates.CertificatePersistent'>

            <class 'ftwpki.baselibs.zodb.certificates.CertificateCollection'>

            >>> new_item._payload._parent()
            CertificatePersistent(type: Certificate length: 1)

            <CertificateCollection type='UOBTree' items=1 catalogs=1>

            >>> new_item
            CertificatePersistent(type: Certificate length: 1)

            >>> new_item._payload
            CertificateEntry(serial_number='1', cert_type='Server', status='V', not_before=None, not_after=None, subject=None, san=SanEntries(dns_names=[], ip_addresses=[], emails=[], uris=[]), ocsp_uris=[], crl_uris=[], path_length=None, revocation_date=None, revocation_reason=None)

            >>> collect._p_changed
            False

            >>> new_item._payload.san.dns_names.append("www.excample.org")

            >> dir(new_item)

            >>> new_item._p_changed
            True

            >>> collect._p_changed
            False

            >>> collect
            <CertificateCollection type='UOBTree' items=1 catalogs=1>

            >>> collect.add(item2)

            >>> collect
            <CertificateCollection type='UOBTree' items=2 catalogs=1>

            >>> transaction.commit()

            >>> for k,v in collect._catalogues["main"].indices.items(): #doctest: +ELLIPSIS
            ...     print(f"{k}: {v}")
            ca: <BTrees.OOBTree.OOBTree object at ... oid ... in <ZODB.Connection.Connection object at ...>>
            cert_type: <BTrees.OOBTree.OOBTree object at ... oid ... in <ZODB.Connection.Connection object at ...>>
            serial_number: <BTrees.OOBTree.OOBTree object at ... oid ... in <ZODB.Connection.Connection object at ...>>
            type: <BTrees.OOBTree.OOBTree object at ... oid ... in <ZODB.Connection.Connection object at ...>>



            >>> server_certs = collect._catalogues["main"].indices["cert_type"].get("Server")

            >>> server_certs
            OOSet([1, 2])

            >>> collect.get(server_certs[0]).serial_number
            '1'

            >>> collect.list_catalogues()
            ['main']

            >>> collect.list_indices("main") #doctest: +NORMALIZE_WHITESPACE
            ['ca', 'cert_type', 
             'common_name', 'country_name', 
             'email', 'locality_name', 
             'not_after', 'not_before', 
             'organization_name', 'organizational_unit_name', 
             'serial_number', 'state_or_province_name', 
             'status', 'type']

            >>> nb = dict(collect._catalogues["main"].indices["not_before"].items())

            >>> nb
            {None: OOSet([1, 2])}

>>> from ftwpki.baselibs.zodb.certdb import ZODBManager

>>> zm = ZODBManager(None)

>>> zm.root
Traceback (most recent call last):
    ...
RuntimeError: No database connection open!

>>> zm.abort()

>>> with zm as z:
...     raise Exception("Test")
Traceback (most recent call last):
    ...
Exception: Test

>>> with zm as z:
...     o = z.open()
...     o is z
True

>>> te_cp= CertificatePersistent(idx_man,CertificateEntry(**certentry),None)

>>> te_cp._set_parent(None)

>>> te_cp.ca = 123456789

>>> te_cp.cert_type = "ClientServer"

