#! /usr/bin/env python3
"""
Build clatex-sl.vsix (VS Code extension for .sl files) without needing
node/vsce. pdf.js (used by the preview) is downloaded the first time into
media/pdfjs. Install with:

    code --install-extension clatex-sl.vsix
"""

import os
import json
import io
import hashlib
import tarfile
import zipfile
import urllib.request

here = os.path.dirname(os.path.abspath(__file__))
pkg = json.load(open(os.path.join(here, 'package.json')))

PDFJS_VERSION = '3.11.174'
PDFJS_SHA256 = '11402926f38e7d5c71e63f4c3fdcfcb9172afd5bd202900994cecfa8ee7a98c4'
PDFJS_FILES = {'package/build/pdf.min.js': 'pdf.min.js',
               'package/build/pdf.worker.min.js': 'pdf.worker.min.js',
               'package/LICENSE': 'LICENSE.txt'}

pdfjs_dir = os.path.join(here, 'media', 'pdfjs')
if not all(os.path.isfile(os.path.join(pdfjs_dir, f)) for f in PDFJS_FILES.values()):
    url = 'https://registry.npmjs.org/pdfjs-dist/-/pdfjs-dist-%s.tgz' % PDFJS_VERSION
    print('Downloading', url)
    data = urllib.request.urlopen(url).read()
    if hashlib.sha256(data).hexdigest() != PDFJS_SHA256:
        raise SystemExit('pdfjs-dist checksum mismatch')
    os.makedirs(pdfjs_dir, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for member, name in PDFJS_FILES.items():
            with open(os.path.join(pdfjs_dir, name), 'wb') as f:
                f.write(tar.extractfile(member).read())

files = ['package.json', 'extension.js', 'figures.js', 'preview.js', 'templates.js', 'templates.json',
         'language-configuration.json',
         'syntaxes/sl.tmLanguage.json', 'media/preview.js', 'media/preview.css', 'media/icon.svg'] + \
        ['media/pdfjs/' + f for f in PDFJS_FILES.values()]

manifest = f"""<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011" xmlns:d="http://schemas.microsoft.com/developer/vsx-schema-design/2011">
  <Metadata>
    <Identity Language="en-US" Id="{pkg['name']}" Version="{pkg['version']}" Publisher="{pkg['publisher']}" />
    <DisplayName>{pkg['displayName']}</DisplayName>
    <Description xml:space="preserve">{pkg['description']}</Description>
    <Categories>Programming Languages</Categories>
    <Properties>
      <Property Id="Microsoft.VisualStudio.Code.Engine" Value="{pkg['engines']['vscode']}" />
    </Properties>
  </Metadata>
  <Installation>
    <InstallationTarget Id="Microsoft.VisualStudio.Code" />
  </Installation>
  <Dependencies />
  <Assets>
    <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true" />
  </Assets>
</PackageManifest>
"""

content_types = """<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension=".js" ContentType="application/javascript" />
  <Default Extension=".json" ContentType="application/json" />
  <Default Extension=".css" ContentType="text/css" />
  <Default Extension=".svg" ContentType="image/svg+xml" />
  <Default Extension=".txt" ContentType="text/plain" />
  <Default Extension=".vsixmanifest" ContentType="text/xml" />
</Types>
"""

out = os.path.join(here, '%s.vsix' % pkg['name'])
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('extension.vsixmanifest', manifest)
    z.writestr('[Content_Types].xml', content_types)
    for f in files:
        if f.endswith('.json'):
            json.load(open(os.path.join(here, f)))  # check valid json
        z.write(os.path.join(here, f), 'extension/' + f)

print('Created', out)
