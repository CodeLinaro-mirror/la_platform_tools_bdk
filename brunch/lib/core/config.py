#
# Copyright (C) 2015 The Android Open Source Project
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

import os
import sqlite3
import string
import sys
import uuid

import util

class Store(object):
  """config.Store
    A sqlite3-backed dict interface for storing persistent data.
    Usage:
      cd = config.Store('data.db')
      cs['mykey'] = 'my val'
      print cs['mykey']
      'mykey'
  """

  # Fields of the store that can be accessed as properties.
  REQUIRED_PROPS = []
  OPTIONAL_PROPS = []

  PREFIX = 'data_'

  def __init__(self, table='data', file_path='config.db'):
    self._conn = None
    self._path = file_path
    self._table = table
    self._initialized = False

  def _setup(self):
    if self._initialized: return True
    self._conn = sqlite3.connect(self._path);
    self._conn.execute('create table if not exists %s (key text, val text)' % self._table)
    self._initialized = True

  def dict(self):
    """Dumps the entire table as a dict"""
    if not self._initialized: self._setup()
    c = self._conn.cursor()
    d = {}
    for row in c.execute("select key, val from %s" % self._table):
      d[row[0]] = row[1]
    return d

  def _Get(self, key):
    if not self._initialized: self._setup()
    c = self._conn.cursor()
    c.execute("select val from %s where key=?" % self._table, (key, ))
    ret = c.fetchone()
    if ret:
      return ret[0]
    return None

  def _Set(self, key, val):
    if not self._initialized: self._setup()
    c = self._conn.cursor()
    if self._Get(key):
      c.execute("update %s set val=? where key=?" % self._table, (val, key))
    else:
      c.execute("insert into %s values (?, ?)" % self._table, (key, val))
    self._conn.commit()

  def __getitem__(self, key):
    if key in self.properties():
      key = self.PREFIX + key
    return self._Get(key)

  def __setitem__(self, key, value):
    if key in self.properties():
      key = self.PREFIX + key
    return self._Set(key, value)

  def __getattr__(self, name):
    if name in self.properties():
      return self._Get('%s%s' % (self.PREFIX, name))
    if name[0] == '_':
      return super(Store, self).__getattr__(name)
    raise AttributeError, "AttributeError: '%s' object has no attribute '%s'" % (type(self), name)

  def __setattr__(self, name, value):
    if name in self.properties():
      return self._Set('%s%s' % (self.PREFIX, name), value)
    if name[0] == '_':
      return super(Store, self).__setattr__(name, value)
    raise AttributeError, "AttributeError: '%s' object has no attribute '%s'" % (type(self), name)

  def complete(self):
    """Returns true if all expected properties are set."""
    for p in self.REQUIRED_PROPS:
      if self._Get('%s%s' % (self.PREFIX, p)) is None:
        return False
    return True

  @classmethod
  def properties(cls):
    """Returns the superset of required and optional props"""
    return (cls.REQUIRED_PROPS + cls.OPTIONAL_PROPS)


class UserStore(Store):
  REQUIRED_PROPS = ['metrics_opt_in', 'uid']
  PREFIX = 'user_'

  def __init__(self, table='user', file_path=util.USER_DB):
    super(UserStore, self).__init__(table, file_path)

  def initialize(self, opt_in=None):
    """Sets up the user store.

    Prompts the user for information when necessary.
    """
    # Check for opt in
    print ("To help improve the quality of this product, we collect\n"
           "anonymized data on how the BDK is used. You may choose to opt out\n"
           "of this collection now (by choosing 'N' at the below prompt),\n"
           "or at any point in the future by running the following command:\n"
           "    brunch config metrics disable")
    while opt_in is None:
      print 'Do you want to help improve the Project Brillo BDK?'
      print '(Y/n) ',
      sys.stdout.flush()
      choice = sys.stdin.readline().strip().upper()
      if not choice or choice == 'Y':
        opt_in = True
      elif choice == 'N':
        opt_in = False
    self.metrics_opt_in = opt_in

    self.uid = str(uuid.uuid4())

class ProductStore(Store):
  REQUIRED_PROPS = [ 'name', 'device', 'manufacturer', \
                     'buildtype', 'bdk_version', 'type' ]
  OPTIONAL_PROPS = [ 'java' ]
  PREFIX = 'product_'

  def __init__(self, product_path, table='product'):
    super(ProductStore, self).__init__(table,
      file_path=os.path.join(product_path, util.PRODUCT_DB))

  # Disallow bypassing with []
  def __getitem__(self, name):
    raise TypeError, "TypeError: '%s' object has no attribute '__getitem__'" % (
      type(self))

  # Disallow bypassing with []
  def __setitem__(self, name, value):
    raise TypeError, "TypeError: '%s' object has no attribute '__setitem__'" % (
      type(self))

class FileStore(object):
  """config.FileStore
    A file-backed dict interface for storing persistent data.

    Usage:
      cd = config.FileStore(os.path.join(PRODUCT_DIR, 'data_dir'))
      cd['myprefix/mykey'] = 'my val'
      print cd['myprefix/mykey']
      'my val'
  """
  def __init__(self, path_prefix='config'):
    self._prefix = path_prefix

  def _load(self, keyfile):
    """Reads in the contents of |keyfile| stripping out comments and newlines"""
    value = ''
    if not os.path.exists(keyfile):
      return value
    with open(keyfile, 'r') as f:
      for line in f:
        if line[0] == '#':
          continue
        value += string.replace(line, '\n', ' ')
    return string.strip(value)

  def _save(self, keyfile, value, valid):
    """Write |value| to |keyfile| if |value| is in a non-empty |valid|"""
    if type(value) != str:
      raise TypeError, 'value must be a str'
    if type(valid) is list and len(valid) > 0:
      if not value in valid:
        raise ValueError, 'value must be one of %s' % valid
    if not os.path.exists(os.path.dirname(keyfile)):
      os.makedirs(os.path.dirname(keyfile))
    with open(keyfile, 'w') as f:
      # Note, if comments are written, they will not be read back in!
      f.write(value)

  def properties():
    """Returns the valid item keys and any validation lists which may be stored in this FileStore."""
    return {}

  def _key_to_path(self, key):
    """Converts a key of [key0/[key2/[.../]]key to a host-compatible path"""
    return os.path.join(self._prefix, *string.split(key, '/'))

  def __getitem__(self, key):
    if key in self.properties():
      keyfile = self._key_to_path(key)
      return self._load(keyfile)
    raise KeyError, key

  def __setitem__(self, key, value):
    if key in self.properties():
      keyfile = self._key_to_path(key)
      return self._save(keyfile, value, self.properties()[key])
    raise KeyError, key

  # TODO(wad) what should be added to use this directly as a dict.
  def dict(self):
    d = {}
    for p in self.properties():
      d[p] = self[p]
    return d

class ProductFileStore(FileStore):
  def __init__(self, product_path):
    super(ProductFileStore, self).__init__(os.path.join(product_path, 'config'))

  def properties(self):
    return { 'name':[], 'brand':[], 'device':[], 'manufacturer':[], 'bdk/version':[], \
             'bdk/buildtype':['eng', 'user', 'userdebug'], \
             'bdk/java':['0', '1'], 'brillo/product_id':[], 'copy_files':[], \
             'brillo/crash_server':[], 'packages':[]}
