from escher import __schema_version__, __map_model_version__
from escher import Builder
from escher.plots import (
    _load_resource,
    _read_bundled_js,
    server_index,
    model_json_for_name,
    map_json_for_name,
)
from escher.urls import get_url

import base64
import os
import sys
from os.path import join, basename
import json
import re
from pytest import raises, mark, param, skip
from urllib.error import URLError
import pandas as pd
import cobra


@mark.web
def test_server_index():
    index = server_index()
    map_0 = index['maps'][0]
    assert 'organism' in map_0
    assert 'map_name' in map_0
    model_0 = index['models'][0]
    assert 'organism' in model_0
    assert 'model_name' in model_0


# helper functions


def test_load_resource_json(tmpdir):
    test_json = '{"r": "val"}'
    assert _load_resource(test_json, 'name') == test_json


def test_load_resource_long_json(tmpdir):
    # this used to fail on Windows with Python 3
    test_json = '{"r": "' + ('val' * 100000) + '"}'
    assert _load_resource(test_json, 'name') == test_json


def test_load_resource_directory(tmpdir):
    directory = os.path.abspath(os.path.dirname(__file__))
    val = _load_resource(join(directory, 'example.json'), 'name').strip()
    assert val == '{"r": "val"}'


def test_load_resource_invalid_file(tmpdir):
    with raises(ValueError) as err:
        p = join(str(tmpdir), 'dummy')
        with open(p, 'w') as f:
            f.write('dummy')
        _load_resource(p, 'name')
        assert 'not a valid json file' in err.value


@mark.web
def test_load_resource_web(tmpdir):
    url = '/'.join([get_url('map_download'),
                    'Escherichia%20coli/iJO1366.Central%20metabolism.json'])
    _ = json.loads(_load_resource(url, 'name'))


def look_for_string(st, substring):
    """Look for the string in the substring. This solves a bug in py.test
    for these cases"""
    try:
        found = st.find(substring)
        assert found > -1
    except AssertionError:
        raise AssertionError('Could not find\n\n{substring}\n\nin\n\n{st}'
                             .format(substring=substring, st=st))


def test_save_html(tmpdir):
    b = Builder(map_json='"useless_map"', model_json='"useless_model"')
    filepath = join(str(tmpdir), 'builder.html')
    b.save_html(filepath)
    with open(filepath, 'r') as f:
        html = f.read()

    look_for_string(
        html,
        'escher.Builder(data.map_data, data.model_data, ',
    )
    look_for_string(
        html,
        "map_data = JSON.parse(b64DecodeUnicode('InVzZWxlc3NfbWFwIg=='))",
    )
    look_for_string(
        html,
        "model_data = JSON.parse(b64DecodeUnicode('InVzZWxlc3NfbW9kZWwi'))",
    )
    assert 'embedded_css =' not in html


def test_save_html_includes_data_and_options(tmpdir):
    b = Builder(reaction_data={'GAPD': 10}, hide_secondary_metabolites=True)
    b.gene_data = {'b1779': 2}
    filepath = join(str(tmpdir), 'builder.html')
    b.save_html(filepath)
    with open(filepath, 'r') as f:
        html = f.read()

    match = re.search(r"newOptions = JSON.parse\(b64DecodeUnicode\('([^']*)'\)\)",
                      html)
    options = json.loads(base64.b64decode(match.group(1)))
    assert options['reaction_data'] == {'GAPD': 10}
    assert options['gene_data'] == {'b1779': 2}
    assert 'metabolite_data' not in options
    assert options['hide_secondary_metabolites'] is True


def test_save_html_embedded_css(tmpdir):
    # ok with embedded_css arg
    b = Builder(embedded_css='useless_css')
    filepath = join(str(tmpdir), 'builder.html')
    b.save_html(filepath)
    with open(filepath, 'r') as f:
        html = f.read()

    look_for_string(
        html,
        "embedded_css = b64DecodeUnicode('dXNlbGVzc19jc3M=')",
    )


def _save_html_text(tmpdir, **kwargs):
    filepath = join(str(tmpdir), 'builder.html')
    Builder().save_html(filepath, **kwargs)
    with open(filepath, 'r', encoding='utf-8') as f:
        return f.read()


def test_save_html_embeds_bundled_js(tmpdir):
    html = _save_html_text(tmpdir, js_source='local')
    bundle = _read_bundled_js()
    # the JavaScript comes from the installed package, not from a CDN
    assert bundle in html
    assert 'unpkg.com' not in html
    assert 'sourceMappingURL' not in html
    # exactly one closing tag per <script> element
    assert html.count('<script') == html.count('</script>') == 2
    # the bundle has non-ASCII characters, so the charset must come first
    assert html.index('<meta charset="utf-8"/>') < 1024


def test_read_bundled_js_escapes_closing_script_tags(tmpdir, monkeypatch):
    fake = join(str(tmpdir), 'escher.min.js')
    with open(fake, 'w', encoding='utf-8') as f:
        f.write('var a="</script>",b="</SCRIPT>";\n'
                '//# sourceMappingURL=escher.min.js.map\n')
    monkeypatch.setattr('escher.plots.get_filepath', lambda key: fake)
    js = _read_bundled_js()
    assert js == 'var a="<\\/script>",b="<\\/SCRIPT>";\n'


def test_bundled_js_inlines_cleanly():
    assert not re.search(r'</script', _read_bundled_js(), flags=re.IGNORECASE)


@mark.parametrize('kwargs', [{}, {'js_source': 'cdn'}])
def test_save_html_cdn(tmpdir, kwargs):
    # loading from the CDN is the default
    html = _save_html_text(tmpdir, **kwargs)
    look_for_string(html, '<script src="%s"></script>' % get_url('escher_min'))
    assert len(html) < 10000


def test_save_html_bad_js_source(tmpdir):
    with raises(ValueError):
        _save_html_text(tmpdir, js_source='nowhere')


def test_Builder_options():
    b = Builder(metabolite_no_data_color='blue')
    assert b.metabolite_no_data_color == 'blue'
    b.metabolite_no_data_color = 'white'
    assert b.metabolite_no_data_color == 'white'


@mark.parametrize('data,expected', [
    param(pd.Series({'x': 1}), {'x': 1}),
    param({'x': 1}, {'x': 1}),
    param(None, None),
    param({}, {}),
    param(
        pd.DataFrame([{'x': 1, 'y': 3}, {'x': 2}]).T,
        [{'x': 1, 'y': 3}, {'x': 2}]
    )
])
def test_handling_cobra_fluxes(data, expected):
    b = Builder(reaction_data=data,
                gene_data=data,
                metabolite_data=data)
    assert b.reaction_data == expected
    assert b.gene_data == expected
    assert b.metabolite_data == expected


def test_widget_bundle():
    import escher.plots
    bundle = join(os.path.dirname(escher.plots.__file__), 'static',
                  'escher-widget.js')
    assert os.path.isfile(bundle)
    assert 'render' in str(Builder()._esm)


def test_option_names():
    b = Builder()
    assert b._option_names == sorted(b.traits(option=True))
    assert 'reaction_data' in b._option_names
    assert 'full_screen_button' in b._option_names
    assert 'map_json' not in b._option_names


def test_selection_traits():
    b = Builder()
    assert b.selected_reaction == ''
    assert b.selected_metabolite == ''
    assert b.selected_reaction_event == {}
    assert b.selected_metabolite_event == {}


def test_data_reads_back_as_python_objects():
    b = Builder(reaction_data={'PGI': 1.0})
    assert b.reaction_data == {'PGI': 1.0}
    b.reaction_data = None
    assert b.reaction_data is None


def test_model_and_names_read_back():
    model = cobra.Model('test_model')
    b = Builder(model=model, map_json='"a_map"')
    assert b.model is model
    assert b.map_json == '"a_map"'
    assert b.model_name is None
    assert b.map_name is None
    assert json.loads(b._loaded_model_json)['id'] == 'test_model'
    assert json.loads(b._loaded_map_json) == 'a_map'

    b.model = None
    assert b._loaded_model_json is None
    b.map_json = None
    assert b._loaded_map_json is None


def test_save_html_uses_current_model_and_css(tmpdir):
    b = Builder(map_json='"a_map"', model_json='"first_model"')
    b.model_json = '"second_model"'
    b.embedded_css = 'new_css'
    filepath = join(str(tmpdir), 'builder.html')
    b.save_html(filepath)
    with open(filepath, 'r') as f:
        html = f.read()
    assert base64.b64encode(b'"second_model"').decode() in html
    assert base64.b64encode(b'new_css').decode() in html


# JavaScript Builder options that are deliberately not available in Python
UNAVAILABLE_OPTIONS = {
    'fill_screen', 'tooltip_component', 'first_load_callback',
    'unique_map_id', 'ignore_bootstrap',
}


def test_python_options_match_javascript_builder():
    builder_jsx = join(os.path.dirname(__file__), '..', '..', '..', 'src',
                       'Builder.jsx')
    if not os.path.isfile(builder_jsx):
        skip('JavaScript source not available')
    with open(builder_jsx) as f:
        source = f.read()
    # the defaults are the first object passed to utils.set_options, which
    # ends where the second object (options that must be numbers) begins
    defaults = source.split('const optionsWithDefaults = utils.set_options(')[1]
    defaults = defaults.split('\n    }, {')[0]
    js_options = set(re.findall(r'^\s+([a-z_0-9]+):', defaults, re.M))
    assert js_options, 'could not parse options from Builder.jsx'
    python_options = set(Builder().traits(option=True))
    assert js_options - UNAVAILABLE_OPTIONS == python_options


def test_newer_options(tmpdir):
    b = Builder(reaction_font_size=40, show_reaction_data_animation=True,
                open_in_vmh=True)
    b.background_image_url = 'https://example.com/background.png'
    filepath = join(str(tmpdir), 'builder.html')
    b.save_html(filepath)
    with open(filepath, 'r') as f:
        html = f.read()
    match = re.search(r"newOptions = JSON.parse\(b64DecodeUnicode\('([^']*)'\)\)",
                      html)
    options = json.loads(base64.b64decode(match.group(1)))
    assert options['reaction_font_size'] == 40
    assert options['show_reaction_data_animation'] is True
    assert options['open_in_vmh'] is True
    assert options['background_image_url'] == \
        'https://example.com/background.png'
