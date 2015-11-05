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

"""As needed, hand-coded stubs for writing tests in lib/"""

import copy
import os
import string


class StubOs(object):
  """Replacement for os.* as needed"""
  should_makedirs = []
  @classmethod
  def makedirs(cls, path):
    if path in cls.should_makedirs:
      return True
    raise OSError, 'computer says no'

  class path(object):
    should_exist = []
    @classmethod
    def exists(cls, path):
      if path in cls.should_exist:
        return True
      return False

    @classmethod
    def join(cls, *components):
      return os.path.join(*components)

    @classmethod
    def dirname(cls, f):
      return os.path.dirname(f)


class StubFileIter(object):
  """Pass-through iterator for StubFile"""
  def __init__(self, next):
    self._next = next
    self._line = 0

  def next(self):
    self._line += 1
    return self._next(self._line - 1)


class StubFile(object):
  """Stub for filling in for a file object"""
  def __init__(self, contents=''):
    self.contents = string.split(contents, '\n')
    self.line = 0

  def __iter__(self):
    return StubFileIter(self.next)

  def next(self, line):
    """Return the next line"""
    suffix = '\n'
    if len(self.contents) -1 == line:
      suffix = '';
    return self.contents[line] + suffix

  def read(self):
    return string.join(self.contents, '\n')

  def write(self, contents):
    """Currently clobbers all contents and doesn't fix iters."""
    self.contents = string.split(contents, '\n')


class StubOpen(object):
  """Wraps both the open() object and the special handler"""
  files = []
  def __init__(self, path, files):
    self.files = files
    self.path = path

  @classmethod
  def open(cls, path, *args):
    return StubOpen(path, cls.files)

  def file(self):
    if len(self.files):
      return self.files.pop()
    return None

  def __enter__(self):
    return self.file()

  def __exit__(self, type, value, traceback):
     return True


class StubFactory(object):
  """A simple copy.copy wrapper for stub classes"""
  @classmethod
  def new(cls, obj):
    return copy.copy(obj)
