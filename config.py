"""
Configuration Management for UglyFeed
"""

import copy
from pathlib import Path
import yaml

CONFIG_PATH = Path("config.yaml")
FEEDS_PATH = Path("input/feeds.txt")



def load_config(config_file=CONFIG_PATH):
    """Load the configuration from the specified YAML file."""
    if isinstance(config_file, str):
        config_file = Path(config_file)

    try:
        if config_file.exists():
            with open(config_file, "r", encoding='utf-8') as f:
                return yaml.safe_load(f)
        return {}
    except yaml.YAMLError as e:
        raise Exception(f"Error loading YAML configuration: {e}") from e
    except Exception as e:
        raise Exception(f"Failed to load configuration from {config_file}: {e}") from e

def ensure_default_config(config_data):
    """Ensure all required keys are in the config_data with default values."""
    defaults = {
        'input_feeds_path': "input/feeds.txt",
        'similarity_threshold': 0.5,
        'preprocessing': {
            'remove_html': True,
            'lowercase': True,
            'remove_punctuation': True,
            'lemmatization': True,
            'use_stemming': False,
            'stop_words': 'italian',
            'additional_stopwords': [],
            'min_word_length': 2,
        },
        'vectorization': {
            'method': 'tfidf',
            'ngram_range': [1, 2],
            'max_df': 0.85,
            'min_df': 0.01,
            'max_features': 5000,
        },
        'api_config': {
            'selected_api': "Groq",
            'openai_api_url': "https://api.openai.com/v1",
            'openai_api_key': "",
            'openai_model': "gpt-3.5-turbo",
            'groq_api_url': "https://api.groq.com/openai/v1",
            'groq_api_key': "",
            'groq_model': "llama3-8b-8192",
            'ollama_api_url': "http://localhost:11434/api/chat",
            'ollama_model': "phi3",
            'anthropic_api_key': "your_anthropic_api_key",
            'anthropic_api_url': "https://api.anthropic.com/v1/messages",
            'anthropic_model': "claude-haiku-5-5"
        },
        'folders': {
            'output_folder': "output",
            'rewritten_folder': "rewritten"
        },
        'prompt_file': "prompt_IT.txt",
        'max_items': 50,
        'max_age_days': 10,
        'feed_title': "UglyFeed RSS",
        'feed_link': "https://github.com/fabriziosalmi/UglyFeed",
        'feed_description': "A dynamically generated feed using UglyFeed.",
        'feed_language': "it",
        'feed_self_link': "https://raw.githubusercontent.com/fabriziosalmi/UglyFeed/main/examples/uglyfeed-source-1.xml",
        'author': "UglyFeed",
        'category': "Technology",
        'copyright': "UglyFeed",
        'moderation': {
            'enabled': False,
            'words_file': 'moderation/IT.txt',
            'allow_duplicates': False
        },
        'scheduling_enabled': False,
        'scheduling_interval': 4,
        'scheduling_period': 'hours',
        'http_server_port': 8001,
        'enable_github': False,
        'enable_gitlab': False,
        'github_repo': 'your_github_username/uglyfeed-cdn',
        'github_token': 'your_github_token',
        'gitlab_repo': 'your_gitlab_username/uglyfeed-cdn',
        'gitlab_token': 'your_gitlab_token',
        'tts': {
            'input': "rewritten",
            'output': "media",
            'language': "it",
            'speed_factor': 1.25,
            'enable_tts': False
        }
    }

    def recursive_update(d, u):
        """Recursively fill dictionary d with the keys of u it is missing."""
        for k, v in u.items():
            if isinstance(v, dict) and isinstance(d.get(k), dict):
                recursive_update(d[k], v)
            elif d.get(k) is None:
                d[k] = v
        return d

    # A copy: the caller's dict stays as it was passed.
    return recursive_update(copy.deepcopy(config_data) if config_data else {}, defaults)

def resolve_prompt_file(prompt_file, base_dir=None):
    """Return the prompt file as an absolute path, or raise ValueError.

    The GUI reads and writes the prompt file named by the user, so the name must
    resolve (symbolic links included) to a .txt file inside the application
    directory: no source file, no file outside the application.
    """
    base = Path(base_dir if base_dir is not None else Path.cwd()).resolve()
    candidate = (base / str(prompt_file).strip()).resolve()
    if not candidate.is_relative_to(base) or candidate.suffix.lower() != '.txt':
        raise ValueError(
            f"The prompt file must be a .txt file inside {base}: {prompt_file!r} is not."
        )
    return candidate

def save_configuration(config_data, feeds):
    """Save configuration and feeds to file."""
    try:
        with open(CONFIG_PATH, "w", encoding='utf-8') as f:
            yaml.dump(config_data, f)
        with open(FEEDS_PATH, "w", encoding='utf-8') as f:
            f.write(feeds)
    except Exception as e:
        raise Exception(f"Failed to save configuration: {e}") from e

# Usage example
if __name__ == "__main__":
    config = load_config()
    config = ensure_default_config(config)
    save_configuration(config, "https://example.com/rss/feed\nhttps://another.com/rss/feed")
