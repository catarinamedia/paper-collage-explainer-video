"""Themes: the colours, papers and fonts a video uses. Load one from themes/*.yaml or pass your own dict."""
import os
from dataclasses import dataclass, field

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
THEMES = os.path.join(os.path.dirname(HERE), 'themes')


@dataclass
class Theme:
    name: str = 'neutral'
    background: list = field(default_factory=lambda: ['#C9B48F', '#B79F78'])   # backdrop gradient, top to bottom
    pattern: str = 'dots'                    # backdrop pattern: dots, grid, lines, stripes, waves, none
    pattern_color: str = '#FFFFFF'
    pattern_opacity: float = 0.12
    papers: list = field(default_factory=lambda: ['#FBF7EE', '#F3EBDA', '#FFFFFF', '#E9DFC9', '#DCE6EA'])
    accents: list = field(default_factory=lambda: ['#D9573B', '#2F6F8F', '#E8B44A'])
    ink: str = '#22201C'
    note_papers: list = field(default_factory=lambda: ['lined', '#FFF3B8', 'kraft'])
    tape: str = '#E9DDBF'
    shadow: str = '#2A1E10'                  # colour of the paper shadows
    sheet: str = '#FBF7EE'                   # the big paper every page is built on
    font_title: str = 'Hanken Grotesk:style=ExtraBold'
    font_text: str = 'Hanken Grotesk:style=Regular'
    font_hand: str = 'Caveat:style=Regular'
    grain: float = 0.06                      # paper grain strength over the finished frame

    def paper(self, i):
        return self.papers[i % len(self.papers)]

    def accent(self, i):
        return self.accents[i % len(self.accents)]


def load(theme=None):
    """theme: a Theme, a dict, a name in themes/, a path to a yaml file, or None for the neutral default."""
    if isinstance(theme, Theme):
        return theme
    if theme is None:
        theme = 'neutral'
    if isinstance(theme, str):
        path = theme if theme.endswith(('.yaml', '.yml')) else os.path.join(THEMES, f'{theme}.yaml')
        with open(path) as f:
            theme = yaml.safe_load(f)
    known = Theme.__dataclass_fields__
    unknown = set(theme) - set(known)
    if unknown:
        raise ValueError(f'unknown theme keys: {sorted(unknown)}')
    return Theme(**theme)
