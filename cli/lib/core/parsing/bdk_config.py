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

"""
  This file is the parsing entry point for BDK XML configuration.

  BDK XML configuration is specified in the schemas/ path and
  all input files should be verifiable with a RELAX-NG verifier
  like 'jing'.

  At present, this entry point only performs content validation
  and not formal syntax validation.
"""

from collections import defaultdict
import os
import string
import sys

from core.parsing import common
from core.parsing import pack
from core.parsing import packmap
from core.parsing import packs
from core.parsing import target
from core.parsing import targets
from core.parsing import xml_parser


DEFAULT_DIRS = { 'cache': './bdk.cache', 'output': './bdk.images' }


class BdkConfig(object):
  """bdk_config.BdkConfig

     A Pythonic representation of the BDK XML defined by
     the bdk.rng RELAX NG schema.
  """
  def __init__(self):
    self._version = 1
    self._packmap = packmap.PackMap()
    self._targets = {}
    self._dirs = {}
    self._default_dirs = DEFAULT_DIRS

  def _extract_path(self, node, child_tag):
    """Populates self._dirs[@child_tag] given a @dirs element."""
    for child in node.findall(child_tag):
      if child_tag in self._dirs:
        raise common.LoadError(
          '<{}> declared multiple times'.format(child_tag))
      child.limit_attribs(['path'])
      self._dirs[child_tag] = child.get_attrib('path')

  def _parse_dirs(self, root):
    # Load dirs children and error on duplication.
    for dirs in root.findall('dirs'):
      self._extract_path(dirs, 'cache')
      self._extract_path(dirs, 'output')

    # Swap in defaults for undefined dirs.
    for k in self._default_dirs:
      if k not in self._dirs:
        self._dirs[k] = self._default_dirs[k]

  def _parse_packs(self, root):
    # Populate packmap from packs elements.
    for node in root.findall('packs'):
      p = packs.PacksFactory().new(element=node)
      self._packmap.update(p)

  def _parse_targets(self, root):
    # Populate targets.
    for node in root.findall('targets'):
      t = targets.TargetsFactory.new(self._packmap, element=node)
      for name, tgt in t.targets.iteritems():
        if tgt in self._targets:
          raise common.LoadErrorWithOrigin(tgt.origin,
            'Target "{}" redefined. Previously definition here: "{}"'.format(
              name, self._targets[name]))
        self._targets[name] = tgt

  def from_file(self, src='bdk.xml'):
    """Populates this instance with the BdkConfig from file.

       To validate the resulting BdkConfig,
          bdk_config.packmap.report_missing()
       may be called to identify globally undefined packs.

       And bdk_config.targets[t].create_submap(bdk_config.packmap)
       must be called to identify unsatisfied dependencies or undefined
       pack names per-target.

       Args:
         src: If str, a path to XML file defining a <bdk-config>.
              If file compatible, the XML file.

       Returns:
         self

       Raises:
         IOError
         common.LoadError or ones of its subclasses:
           common.LoadErrorWithOrigin
           common.PathConflictError
           packmap.UpdateError
    """
    if isinstance(src, basestring):
      src = os.path.abspath(src)
    tree = xml_parser.parse(src)
    root = tree.getroot()
    self._origin = root.origin.copy()
    root.limit_attribs(['version'])
    # Ensure we have a bdk-config document.
    if root.tag != 'bdk-config':
      raise common.LoadErrorWithOrigin(root.origin,
        'root node not <bdk-config>')

    if 'version' in root.attrib:
      self._version = root.attrib['version']

    # Pull in each top level element.
    self._parse_dirs(root)
    self._parse_packs(root)
    self._parse_targets(root)
    return self

  @property
  def dirs(self):
    """Returns a dict of the <dirs> content."""
    return self._dirs

  @property
  def packmap(self):
    """Returns the PackMap object."""
    return self._packmap

  @property
  def targets(self):
    """Returns a dict of Targets keyed by name."""
    return self._targets

  def __repr__(self):
    return ('<bdk-config version="{}" origins="{}">'
            '{}{}{}</bdk-config>').format(
      self._version, self.packmap.origins, self.dirs,
      self.packmap.packs, self.targets)
