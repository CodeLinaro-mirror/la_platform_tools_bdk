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
#


"""Unit tests for climanager.py."""


import os
import unittest

from cli import climanager


# The test_cli package contains the necessary file structure to instantiate a
# Cli object with a few commands. See the test_cli package for test command
# implementation.
TEST_COMMAND_PACKAGE = os.path.join(os.path.dirname(__file__), 'test_cli')


class ArgParseTest(unittest.TestCase):
  """Tests Cli argument parsing."""

  def setUp(self):
    self.cli = climanager.Cli('climanager_unittest_cli', TEST_COMMAND_PACKAGE)

  def assert_arg_parsing(self, args, **kwargs):
    """Checks that the parsed args match kwargs exactly.

    This may be called multiple times from a single test, it doesn't
    change any state.

    Args:
      args: a list of string args to parse.
      **kwargs: expected resulting arg values.
    """
    parsed = vars(self.cli._ParseArgs(args))

    # command_type is used internally, make sure it's the correct class.
    self.assertEqual(args[0], parsed.pop('command_type').__name__.lower())

    self.assertDictEqual(kwargs, parsed)

  def test_positional_optional(self):
    """Tests parsing the PositionalOptional command."""
    # Positional arg only.
    self.assert_arg_parsing(('positionaloptional', 'foo'),
                            debug=False, positional='foo', optional=None)

    # Positional arg with --debug.
    for args in (('positionaloptional', '--debug', 'foo'),
                 ('positionaloptional', 'foo', '--debug')):
      self.assert_arg_parsing(args, debug=True, positional='foo', optional=None)

    # Positional and optional arg.
    for args in (('positionaloptional', 'foo', '--optional', 'bar'),
                 ('positionaloptional', '--optional', 'bar', 'foo')):
      self.assert_arg_parsing(args, debug=False, positional='foo',
                              optional='bar')

    # Invalid arguments.
    for args in (('positionaloptional',),
                 ('positionaloptional', 'foo', 'unknown_positional'),
                 ('positionaloptional', 'foo', '--unknown_option'),
                 ('--debug', 'positionaloptional', 'foo')):
      with self.assertRaises(SystemExit):
        self.cli._ParseArgs(args)

  def test_remainder(self):
    """Tests parsing the Remainder command."""
    self.assert_arg_parsing(['remainder'],
                            debug=False, remainder=[])

    # Remainder interaction with a known optional arg.
    self.assert_arg_parsing(['remainder', '--debug'],
                            debug=True, remainder=[])
    self.assert_arg_parsing(['remainder', 'foo'],
                            debug=False, remainder=['foo'])
    self.assert_arg_parsing(['remainder', 'foo', '--debug'],
                            debug=False, remainder=['foo', '--debug'])
    self.assert_arg_parsing(['remainder', '--debug', 'foo', '--debug'],
                            debug=True, remainder=['foo', '--debug'])

    # Remainder interaction with an unknown optional arg.
    # TODO(dpursell): this is the primary case that we want to fix - unknown
    # optional args should be put into remainder, but instead they break
    # argparse (http://b/27795688).
    with self.assertRaises(SystemExit):
      self.cli._ParseArgs(['remainder', '--unknown'])
