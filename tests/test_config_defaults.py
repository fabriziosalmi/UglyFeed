"""Tests for merging the user's configuration over the defaults."""

import os
import sys
import unittest

import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import ensure_default_config  # noqa: E402  pylint: disable=wrong-import-position


class EnsureDefaultConfigTest(unittest.TestCase):
    def test_user_values_are_kept(self):
        config = ensure_default_config({
            'similarity_threshold': 0.9,
            'preprocessing': {'stop_words': 'english'},
            'api_config': {'selected_api': 'OpenAI'},
        })
        self.assertEqual(config['similarity_threshold'], 0.9)
        self.assertEqual(config['preprocessing']['stop_words'], 'english')
        self.assertEqual(config['api_config']['selected_api'], 'OpenAI')

    def test_missing_keys_are_filled_from_defaults(self):
        config = ensure_default_config({'preprocessing': {'stop_words': 'english'}})
        self.assertEqual(config['input_feeds_path'], 'input/feeds.txt')
        self.assertTrue(config['preprocessing']['remove_html'])
        self.assertEqual(config['vectorization']['method'], 'tfidf')

    def test_empty_config_gets_defaults(self):
        self.assertEqual(ensure_default_config(None)['similarity_threshold'], 0.5)
        self.assertEqual(ensure_default_config({})['similarity_threshold'], 0.5)

    def test_caller_dict_is_not_changed(self):
        user = {'preprocessing': {'stop_words': 'english'}}
        ensure_default_config(user)
        self.assertEqual(user, {'preprocessing': {'stop_words': 'english'}})

    def test_defaults_survive_a_yaml_round_trip(self):
        # python config.py saves the result with yaml.dump and every script
        # reads it back with yaml.safe_load, which refuses Python tuples.
        config = ensure_default_config({})
        self.assertEqual(yaml.safe_load(yaml.dump(config)), config)


if __name__ == '__main__':
    unittest.main()
