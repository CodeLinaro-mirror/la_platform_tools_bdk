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

"""As needed, hand-coded stubs for writing tests."""

import os
import string

from core import util


class StubTime(object):
  """Replacement for time.* as needed"""

  def __init__(self):
    self.current_time = 0

  def time(self):
    return self.current_time

class StubShutil(object):
  """Stubs for the shutil module."""

  def __init__(self, stub_os):
    self.os = stub_os
    self.Error = Exception
    self.should_copy = []
    self.should_move = []

  def rmtree(self, directory):
    self.os.path.should_exist = [path for path in self.os.path.should_exist if
                                 not path.startswith(directory)]
    self.os.path.should_be_dir = [path for path in self.os.path.should_be_dir if
                                  not path.startswith(directory)]

  def copytree(self, start, end):
    self.os.path.should_exist += [path.replace(start, end, 1)
                                  for path in self.os.path.should_exist
                                  if path.startswith(start)]
    self.os.path.should_be_dir += [path.replace(start, end, 1)
                                   for path in self.os.path.should_be_dir
                                   if path.startswith(start)]

  def copy2(self, start, end):
    normalized_end = end.rstrip('/')
    if (start, normalized_end) in self.should_copy:
      self.should_copy.remove((start, normalized_end))
    else:
      raise IOError('Not supposed to copy {0} to {1}'.format(start, end))

  def copystat(self, start, end):
    pass

  def move(self, start, end):
    if not (start, end) in self.should_move:
      raise IOError('Not supposed to move {0} to {1}'.format(start, end))
    self.should_move.remove((start, end))


class StubGlob(object):
  """Replacement for glob.* as needed"""

  def __init__(self, stub_os):
    self.os = stub_os

  def iglob(self, pattern):
    # Stub supports only a trailing * as a pattern.
    if pattern.count('*') == 1 and pattern[-1] == '*':
      return [path for path in self.os.path.should_exist
              if path.startswith(pattern[:-1])]
    raise OSError('Unrecognized glob pattern {0}'.format(pattern))

class StubOs(object):
  """Stubs for the os module."""

  def __init__(self):
    self.environ = {}
    self.pathsep = ':'
    self.should_makedirs = []
    self.system_commands = []
    self.system_returns = []
    self.should_chmod = []
    self.path = self.StubPath()

  class _StatVal(object):
    """Stub return type for os.stat."""
    def __init__(self):
      self.st_mode = 0

  def stat(self, path):
    if not self.path.exists(path):
      raise OSError('Can not stat non-existant path "{0}"'.format(path))
    return self._StatVal()

  def chmod(self, path, mode):
    if not (path, mode) in self.should_chmod:
      raise OSError('Not supposed to chmod ({0}, {1})'.format(path, mode))
    self.should_chmod.remove((path, mode))

  def makedirs(self, path):
    path = path.rstrip('/')
    if path in self.should_makedirs:
      self.should_makedirs.remove(path)
      while path != '' and path != '/':
        self.path.should_be_dir.append(path)
        self.path.should_exist.append(path)
        path = os.path.dirname(path)
      return True
    raise OSError('Computer says no to makedirs {0}'.format(path))

  def symlink(self, source, link):
    if self.path.exists(link):
      raise OSError('Link name already exists')
    if not self.path.exists(source):
      raise OSError('Link target does not exist')
    self.path.should_link[link] = source

  def readlink(self, path):
    if path in self.path.should_link:
      return self.path.should_link[path]
    raise OSError('Bad argument to readlink - missing or non-link')

  def remove(self, f):
    while f in self.path.should_exist:
      self.path.should_exist.remove(f)
    while f in self.path.should_link:
      del self.path.should_link[f]

  def walk(self, root):
    # Note: this does not match the specs of os.walk, but is
    # close enough for our purposes.
    return [(p[:p.rfind('/')], None, [p.split('/')[-1]]) for
            p in self.path.should_exist if p.startswith(root) and
            not p in self.path.should_be_dir]

  def listdir(self, root):
    if not self.path.isdir(root):
      raise IOError('{0} is not a dir'.format(root))
    return [self.path.basename(p) for p in self.path.should_exist if
            self.path.dirname(p) == root]

  def system(self, cmdline):
    ret = self.system_returns.pop(0)
    self.system_commands.append(cmdline)
    return ret

  class StubPath(object):
    """Stubs for the os.path module."""

    def __init__(self):
      self.should_exist = []
      self.should_be_dir = []
      self.should_link = {}

    def exists(self, path):
      return path in self.should_exist

    def islink(self, path):
      return path in self.should_link

    def isfile(self, path):
      return path in self.should_exist and not path in self.should_be_dir

    def samefile(self, path1, path2):
      """Subject to infinite loops with cyclical links."""
      while path1 in self.should_link:
        path1 = self.should_link[path1]
      while path2 in self.should_link:
        path2 = self.should_link[path2]
      if not path1 in self.should_exist:
        raise OSError("{0} does not exist".format(path1))
      elif not path2 in self.should_exist:
        raise OSError("{0} does not exist".format(path2))
      else:
        return path1 == path2

    @classmethod
    def join(cls, *components):
      return os.path.join(*components)

    @classmethod
    def dirname(cls, f):
      return os.path.dirname(f)

    @classmethod
    def basename(cls, f):
      return os.path.basename(f)

    def isdir(self, f):
      return f.rstrip('/') in self.should_be_dir

    @classmethod
    def relpath(cls, sub, root):
      # For stub purposes, assume they are actually subpaths; no ..
      return sub[(len(root) + 1):]  # + 1 to cut out the '/'.

    @classmethod
    def abspath(cls, p):
      return os.path.abspath(p)


class StubFile(object):
  """Stubs for a file object."""

  def __init__(self, contents=''):
    self.contents = string.split(contents, '\n')
    self.line = 0

  def __iter__(self):
    return self

  def next(self):
    """Return the next line."""
    result = self.readline()
    if not result:
      raise StopIteration
    return result

  def readline(self):
    """Return the next line."""
    if self.line >= len(self.contents):
      return ''

    suffix = '\n'
    if len(self.contents) -1 == self.line:
      suffix = ''
    result = self.contents[self.line] + suffix
    self.line += 1
    return result

  def read(self):
    return string.join(self.contents, '\n')

  def write(self, contents):
    """Currently clobbers all contents and doesn't fix iters."""
    self.contents = string.split(contents, '\n')


class StubHashlib(object):
  """Stubs for the hashlib module."""

  def __init__(self):
    self.should_return = None

  class StubHash(object):
    def __init__(self, should_return):
      self.should_return = should_return

    def hexdigest(self):
      return self.should_return

  def sha256(self, _):
    return self.StubHash(self.should_return)


class StubOpen(object):
  """Stubs the open() function."""

  def __init__(self, stub_os):
    self.os = stub_os
    self.files = {}

  def open(self, path, *args):
    return self.StubOpenFile(path, self, *args)

  class StubOpenFile(object):
    """Stubs the file object returned from open()."""

    def __init__(self, path, parent, *args):
      self.parent = parent
      self.path = path
      if 'w' in args:
        self.parent.os.path.should_exist.append(self.path)
        if not self.path in self.parent.files:
          self.parent.files[self.path] = StubFile()

    def _file(self):
      if (self.parent.os.path.exists(self.path) and
          self.parent.files.has_key(self.path)):
        return self.parent.files[self.path]
      raise IOError('File {0} does not exist'.format(self.path))

    def __enter__(self):
      return self._file()

    def __exit__(self, exc_type, value, traceback):
      # Nothing to do here, if an exception was raised the caller will re-raise.
      return


class StubSubprocess(object):
  """Stubs for the subprocess module."""

  def __init__(self):
    self.call_parameters = []
    self.call_returns = []

  def call(self, args, **kwargs):
    self.call_parameters.append(dict({'args': args}, **kwargs))
    return self.call_returns.pop(0)

  class StubPopen(object):
    """Stubs for the subprocess.Popen class.

    Attributes:
      signature - list of words that combined uniquely identify
                  this particular subprocess. e.g. ["git", "clone"].
      input_args - arguments who's values are input files.
      output_args - arguments who's values are output files.
      positional_inputs - index of positional arguments who's values are input
                          files.
      positional_outputs - index of positional arguments who's values are
                           output files.
      side_effect_creates - additional files that should be created when this
                            subprocess is run.
      return_out - output to out when this subprocess is run.
      return_err - output to err when this subprocess is run.
      return_code - return code of the subprocess when run.
    """

    def __init__(self, stub_os, opener, signature, in_args=None, out_args=None,
                 pos_in=None, pos_out=None, ret_out=None, ret_err=None,
                 ret_code=0):
      self._os = stub_os
      self._open = opener
      self._args = []
      self.signature = signature
      self.input_args = in_args or []
      self.output_args = out_args or []
      self.positional_inputs = pos_in or []
      self.positional_outputs = pos_out or []
      self.return_out = ret_out or None
      self.return_err = ret_err or None
      # The code that should be set once the subprocess is complete.
      self.return_code = ret_code
      # The returncode attribute of the subprocess.
      self.returncode = -1

    def _GetArgByName(self, name):
      return self._args[self._args.index(name) + 1]

    def start(self, args):
      # Make them nicer for processing.
      for arg in args:
        self._args += arg.split('=')

    def communicate(self):
      # Check that all inputs exist.
      for req in self.input_args:
        req_arg = self._GetArgByName(req)
        if not self._os.path.exists(req_arg):
          return ("OUTPUT", "ERROR: input %s to subprocess missing" % req_arg)
      for req_index in self.positional_inputs:
        if not self._os.path.exists(self._args[req_index]):
          return ("OUTPUT", "ERROR: input %s to subprocess missing" %
                            self._args[req_index])

      # "Create" all outputs.
      for out in self.output_args:
        out_arg = self._GetArgByName(out)
        self._os.path.should_exist.append(out_arg)
        self._open.files[out_arg] = StubFile()
      for out_index in self.positional_outputs:
        out_arg = self._args[out_index]
        self._os.path.should_exist.append(out_arg)
        self._open.files[out_arg] = StubFile()

      # Set return code.
      self.returncode = self.return_code
      return (self.return_out, self.return_err)


class StubClone(StubSubprocess.StubPopen):
  def __init__(self):
    super(StubClone, self).__init__(['git', 'clone'], pos_out=[-1], ret_code=-1)

  def communicate(self):
    ret = super(StubClone, self).communicate()
    self._os.path.should_exist.append(self._os.path.join(self._args[-1],
                                                         '.git'))
    return ret


class StubPopener(object):
  """Stubs for our core.popen.Popener class."""

  def __init__(self, stub_os, opener):
    self._os = stub_os
    self._open = opener
    self.commands = []

  def AddCommand(self, signature, in_args=None, out_args=None, pos_in=None,
                 pos_out=None, ret_out=None, ret_err=None, ret_code=0):
    self.commands.append(StubSubprocess.StubPopen(
        self._os, self._open, signature, in_args, out_args, pos_in, pos_out,
        ret_out, ret_err, ret_code))

  def PopenPiped(self, args, **_):
    for command in self.commands:
      if set(command.signature).issubset(set(args)):
        command.start(args)
        return command


class StubStdout(object):
  """Replacement for Stdout for easy access to what was printed."""

  def __init__(self):
    self.printed = ""

  def write(self, message):
    self.printed += message


class StubUtil(object):
  """Stubs for our core.util module."""

  def __init__(self, bdk_path='/some/bdk/path', bdk_version='99.99',
               dev_tools_path='/dev/tools'):
    self.bdk_path = bdk_path
    self.bdk_version = bdk_version
    self.dev_tools_path = dev_tools_path

  def GetBDKPath(self, *relpath):
    return os.path.join(self.bdk_path, *relpath)

  def GetDevToolsPath(self, *relpath):
    return os.path.join(self.dev_tools_path, *relpath)

  def GetBDKVersion(self):
    return self.bdk_version

  @classmethod
  def AsShellArgs(cls, ary):
    return util.AsShellArgs(ary)

  @classmethod
  def GetExitCode(cls, retval):
    if retval == 0:
      return 0
    else:
      return 1
