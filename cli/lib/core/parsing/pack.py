#
# Copyright (C) 2016 The Android Open Source Project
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


"""This file provides all Pack element related parsing."""

import os

from core.parsing import common


WILDCARD = '*'


class Pack(object):
  """Pack objects represent the <pack> element."""
  def __init__(self, namespace, name):
    self._namespace = namespace
    self._name = name
    self._depends = {'requires':[], 'provides':[]}
    self._copies = []
    self._config = []
    self._default_copy = []
    self._origin = common.Origin()

  def _alias_puidlist(self, old_ns, new_ns, puidlist):
    """Takes a list of pack ids and changes their prefix in a new list."""
    new_list = []
    for puid in puidlist:
      if puid.startswith('{}.'.format(old_ns)):
        new_list += ['{}{}'.format(new_ns, puid[len(old_ns):])]
      else:
        new_list += [puid]
    return new_list

  def alias(self, new_ns):
    """Swap out the namespace prefix in all absolute ids."""
    self._depends['requires'] = self._alias_puidlist(
      self._namespace, new_ns, self._depends['requires'])
    self._depends['provides'] = self._alias_puidlist(
      self._namespace, new_ns, self._depends['provides'])
    self._namespace = new_ns

  @property
  def namespace(self):
    return self._namespace

  @property
  def origin(self):
    """Returns string indicating where the pack was defined."""
    return self._origin

  @property
  def uid(self):
    """Returns the fully qualified unique pack name"""
    return '{}.{}'.format(self._namespace, self._name)

  @property
  def name(self):
    """Returns the namespace-local pack name."""
    return self._name

  @property
  def requires(self):
    """Returns a list of required fully qualified pack unique names."""
    return self._depends['requires']

  @property
  def provides(self):
    """Returns a list of provided fully qualified pack virtual names."""
    return self._depends['provides']

  @property
  def copies(self):
    """Returns the list of child Copy objects."""
    return self._copies

  def __repr__(self):
    s = '<pack name="{}">{}{}{}{}</pack>'.format(
      self._name,
      ''.join(['<provides pack="{}"/>'.format(p)
        for p in self._depends['provides']]),
      ''.join(['<requires pack="{}"/>'.format(p)
        for p in self._depends['requires']]),
      ''.join([str(c) for c in self._copies]),
      self._config or '',  # TODO(wad)
      self._default_copy or ''
    )
    return s

  def load(self, ele):
    """Loads the Pack from a XML element node."""
    self._origin = ele.origin.copy()
    for child in ele.findall('requires'):
      self._depends['requires'] += [child.get_attrib('pack')]
    for child in ele.findall('provides'):
      self._depends['provides'] += [child.get_attrib('pack')]
    for child in ele.findall('copy'):
      c = Copy(self)
      c.load(child)
      self._copies += [c]
    # TODO: config nodes
    for child in ele.findall('config'):
      self._config += "todo"

class CopyType(object):
  DIR = 1
  FILE = 2
  GLOB = 3
  @staticmethod
  def get(path):
    if path.endswith(os.sep):
      return CopyType.DIR
    if path.endswith(WILDCARD):
      return CopyType.GLOB
    return CopyType.FILE

class Copy(object):
  def __init__(self, pack):
    self._pack = pack
    self._dst = ''
    self._dst_type = CopyType.FILE
    self._src = ''
    self._src_type = CopyType.FILE
    self._recurse = False
    self._acls = ''
    self._origin = common.Origin()

  @property
  def pack(self):
    return self._pack

  def load(self, ele):
    """Loads the Pack from a XML element node."""
    self._dst = ele.get_attrib('to')
    self._dst_type = CopyType.get(self._dst)
    self._src = ele.get_attrib('from')
    self._src_type = CopyType.get(self._src)
    recurse = (ele.attrib.get('recurse') or 'false').lower()
    self._origin = ele.origin.copy()
    if recurse == 'true':
      self._recurse = True
    elif recurse == 'false':
      self._recurse = False
    else:
      raise common.LoadErrorWithOrigin(self._origin,
        '<copy> recurse element not "true" or "false"')
    self._recurse = recurse == 'true' or False
    self._reconcile_paths()

  def _reconcile_paths(self):
    if not self._dst.startswith('/'):
      raise common.LoadErrorWithOrigin(self._origin,
        '<copy> destinations must be absolute (start with a /): {}'.format(
          self._dst))
    if self._recurse:
      # Ensure recursive destinations are paths and require a trailing slash.
      # This is pedantic, but it is better to start explicit.
      if not self._dst_type == CopyType.DIR:
        raise common.LoadErrorWithOrigin(self._origin,
          '<copy> specifies recursion but the destination "{}" '
          'does not have a trailing path separator'.format(self._dst))
      # Similarly, recursive sources must be labeled as paths using trailing
      # slashes or end with a wildcard (*) allowing a path to be copied
      # or the contents of a path.
      if self._src_type == CopyType.FILE:
        raise common.LoadErrorWithOrigin(self._origin,
          '<copy> specifies recursion but the source "{}" '
          'does not have a trailing path separator or wildcard'.format(
            self._src))
      # If we're copying the path, we can create a slightly more specific
      # destination and annotate the source with a WILDCARD.
      if self._src_type == CopyType.DIR:
        self._dst = os.path.join(self._dst, os.path.basename(self._src))
        self._src += WILDCARD
        self._src_type = CopyType.GLOB

    # For file copies into a path, compute the final path.
    if not self._recurse:
      if self._dst_type == CopyType.DIR and not self._src_type == CopyType.GLOB:
        self._dst = os.path.join(self._dst, os.path.basename(self._src))
      if self._src_type == CopyType.GLOB and not self._dst_type == CopyType.DIR:
        raise common.LoadErrorWithOrigin(self._origin,
          '<copy> source "{}" uses a wildcard but the '
          'destination "{}" does not have a trailing path separator'.format(
          self._src, self._dst))

    # Absolutize the sources based on the defining file.
    # TODO(wad) Consider allowing a base to be set by Packs on
    #           inclusion of a file.
    if not self._src.startswith('/'):
      base_path = os.path.dirname(self._origin.source_file)
      self._src = os.path.abspath(os.path.join(base_path, self._src))

    # Note, if we end up creating an image root, then we can also absolutize
    # the destinations (excepting wildcards).

    # TODO(wad) set-acls

  @property
  def src(self):
    return self._src

  @property
  def dst(self):
    return self._dst

  @property
  def recurse(self):
    return self._recurse

  def __repr__(self):
    return '<copy to="%s" from="%s" recurse="%s">%s</copy>' % (
      self._dst, self._src, self._recurse, self._acls)
