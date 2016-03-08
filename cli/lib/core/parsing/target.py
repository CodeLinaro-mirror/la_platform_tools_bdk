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


"""This file provides all Target element related parsing."""


from core.parsing import common
from core.parsing import packmap


class Target(object):
  def __init__(self, name):
    self._name = name
    self._pack = None
    self._pack = ''
    self._os = ''
    self._board = ''
    self._build = 'userdebug'
    self._origin = common.Origin()
    # PackMap just for the packs in tree.
    self._packmap = packmap.PackMap()

  def __repr__(self):
    s = '<target name="%s" os="%s" board="%s" build="%s" pack="%s"/>' % (
      self._name,
      self._os,
      self._board,
      self._build,
      self._pack_name,
    )
    return s

  @property
  def pack_name(self):
    return self._pack_name

  @property
  def pack(self):
    return self._pack

  @property
  def origin(self):
    return self._origin

  def load(self, ele, base_packmap):
    """Populates this instance from Element @ele and
       ensures that the base pack is valid and
       can be fulfilled.
    """
    self._origin = ele.origin.copy()
    ele.limit_attribs(['name', 'pack', 'os', 'board', 'build'])
    self._pack_name = ele.get_attrib('pack')
    self._os = ele.get_attrib('os')
    self._board = ele.get_attrib('board')
    if 'build' in ele.attrib:
      self._build = ele.get_attrib('build')
    if self._pack_name not in base_packmap.map:
      raise common.LoadErrorWithOrigin(ele.origin,
        'Target "{}" specifies undefined pack "{}"'.format(self._name,
          self._pack_name))
    # TODO(wad) here and in packmap would be how we inject board as well.
    os_prefix = '{}.'.format(self._os)
    self._packmap = base_packmap.submap(self._pack_name, os_prefix)
    # Add the os specific packs as if they were required before checking.
    self.check_paths()

  def check_paths(self):
    """Checks the subpackmap for destination conflicts.
       As wildcards and recursion leave ambiguity, this is
       best effort to follow the fail-early user experience.
    """
    for dst, copies in self._packmap.copy_destinations.iteritems():
      if len(copies) > 1:
        raise common.PathConflictError(self._origin,
            'Multiple sources for one destination "{}": {}'.format(
              copy.dst, [c.pack.uid for c in copies]))

  @property
  def packmap(self):
    """Return the target-specific packmap."""
    return self._packmap
