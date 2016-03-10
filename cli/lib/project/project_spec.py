#
# Copyright (C) 2016 The Android Open Source ProjectSpec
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
  This file is the parsing entry point for BDK XML project.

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

from project import common
from project import pack
from project import packmap
from project import packs
from project import target
from project import targets
from project import xml_parser


DEFAULT_DIRS = { 'cache': './bdk.cache', 'output': './bdk.images' }


class ProjectSpec(object):
  """ProjectSpec represents the primary interface to a user-defined project.

     The project is created from a BDK project XML file (defined by
     the bdk.rng RELAX NG schema).
  """
  def __init__(self):
    self._version = 1
    self._targets = {}
    self._dirs = {}
    self._packmap = packmap.PackMap()

  @property
  def dirs(self):
    """Returns a dict of the <dirs> content."""
    return self._dirs

  @dirs.setter
  def dirs(self, dirs):
    self._dirs = dirs
    # Swap in defaults for undefined dirs.
    for k in DEFAULT_DIRS:
      if k not in dirs:
        self._dirs[k] = DEFAULT_DIRS[k]

  @property
  def packmap(self):
    """Returns the PackMap object."""
    return self._packmap

  def add_target(self, target):
    if target.name in self._targets:
      raise common.LoadErrorWithOrigin(target.origin,
        'Target "{}" redefined. Previously definition here: "{}"'.format(
          target.name, self._targets[target.name].origin))
    self._targets[target.name] = target

  def add_packs(self, packs_obj):
    self._packmap.update(packs_obj)

  @property
  def targets(self):
    """Returns a dict of Targets keyed by name."""
    return self._targets

  @property
  def origin(self):
    return self._origin

  @origin.setter
  def origin(self, o):
    self._origin = o.copy()

  @property
  def version(self):
    return self._version

  @version.setter
  def version(self, v):
    self._version = v

  def __repr__(self):
    return ('<project version="{}" origins="{}">'
            '{}{}{}</project>').format(
      self._version, self.packmap.origins, self.dirs,
      self.packmap.packs, self.targets)

  @classmethod
  def from_xml(cls, src='project.xml'):
    """Populates this instance with the ProjectSpec from file.

       To validate the resulting ProjectSpec,
          config.packmap.report_missing()
       may be called to identify globally undefined packs.

       And config.targets[t].create_submap(config.packmap)
       must be called to identify unsatisfied dependencies or undefined
       pack names per-target.

       Args:
         src: If str, a path to XML file defining a <project>.
              If file compatible, the XML file.

       Returns:
         instance of ProjectSpec

       Raises:
         IOError
         common.LoadError or ones of its subclasses:
           common.LoadErrorWithOrigin
           common.PathConflictError
           packmap.UpdateError
    """
    project_spec = cls()
    if isinstance(src, basestring):
      src = os.path.abspath(src)
    tree = xml_parser.parse(src)
    root = tree.getroot()
    project_spec.origin = root.origin
    root.limit_attribs(['version'])
    # Ensure we have a project document.
    if root.tag != 'project':
      raise common.LoadErrorWithOrigin(root.origin,
        'root node not <project>')

    if 'version' in root.attrib:
      project_spec.version = root.attrib['version']

    # Pull in each top level element.
    project_spec.dirs = cls.collect_dirs(root, ('output', 'cache'))
    cls.collect_packs(root, project_spec.add_packs)
    cls.collect_targets(root, project_spec.packmap, project_spec.add_target)
    return project_spec

  @staticmethod
  def collect_dirs(root, tags):
    """Collects @tags from <dirs> in a dict and returns it."""
    # Load dirs children and error on duplication.
    dirs = {}
    for node in root.findall('dirs'):
      for child_tag in tags:
        for child in node.findall(child_tag):
          if child_tag in dirs:
            raise common.LoadErrorWithOrigin(child.origin,
              '<{}> declared multiple times'.format(child_tag))
          child.limit_attribs(['path'])
          dirs[child_tag] = child.get_attrib('path')

    return dirs

  @staticmethod
  def collect_packs(root_node, callback):
    """Collects all <Packs> passing them to callback(packs)."""
    for node in root_node.findall('packs'):
      callback(packs.PacksFactory().new(element=node))

  @staticmethod
  def collect_targets(root, packmap, callback):
    """Collects all <target> from <targets> passing them to callback(target)."""
    for node in root.findall('targets'):
      t = targets.TargetsFactory.new(packmap, element=node)
      for name, tgt in t.targets.iteritems():
        callback(tgt)
