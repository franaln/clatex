// Figure paths in .sl files ('! a.pdf b.pdf w=0.4'):
// completions, links, hover, missing-file warnings and updates on file rename/move.
const vscode = require('vscode');
const path = require('path');
const fs = require('fs');

const IMG_EXT = ['.pdf', '.png', '.jpg', '.jpeg', '.eps'];
const BASES = ['', 'images', 'figures'];   // same search dirs as clatex
const SKIP_DIRS = new Set(['.clatex', '.git', 'node_modules']);

const reFigure = /^(\s*!)(\s|$)/;
const reFor = /^(\s*@for\s+.+?\s+in)(\s)/;

function cfg() {
    return vscode.workspace.getConfiguration('clatex');
}

function isFile(p) {
    try {
        return fs.statSync(p).isFile();
    } catch (e) {
        return false;
    }
}

function isDir(p) {
    try {
        return fs.statSync(p).isDirectory();
    } catch (e) {
        return false;
    }
}

function hasGlob(tok) {
    return /[*?[]/.test(tok);
}

function toPosix(p) {
    return p.split(path.sep).join('/');
}

// Figure file tokens of a line: [{text, start, end}] (options 'w=0.3' and {vars} skipped)
function figureTokens(text) {
    const m = reFigure.exec(text);
    if (!m) {
        return [];
    }
    const tokens = [];
    const re = /\S+/g;
    re.lastIndex = m[1].length;
    let t;
    while ((t = re.exec(text)) !== null) {
        const tok = t[0];
        if (tok.includes('=') || tok.includes('{')) {
            continue;
        }
        tokens.push({ text: tok, start: t.index, end: t.index + tok.length });
    }
    return tokens;
}

// Lines outside ``` code blocks
function* slLines(text) {
    const lines = text.split(/\r?\n/);
    let inCode = false;
    for (let i = 0; i < lines.length; i++) {
        if (lines[i].trim().startsWith('```')) {
            inCode = !inCode;
            continue;
        }
        if (!inCode) {
            yield [i, lines[i]];
        }
    }
}

// Resolve a figure as latex/clatex do: relative to the .sl dir, images/ or figures/,
// extension optional. Returns {abs, base, ext} (ext: extension added) or null
function resolveFigure(docDir, tok) {
    const exts = path.extname(tok) ? [''] : [''].concat(IMG_EXT);
    for (const base of BASES) {
        for (const ext of exts) {
            const abs = path.join(docDir, base, tok + ext);
            if (isFile(abs)) {
                return { abs, base, ext };
            }
        }
    }
    return null;
}

function globRegex(seg) {
    let re = '';
    for (let i = 0; i < seg.length; i++) {
        const c = seg[i];
        if (c === '*') {
            re += '[^/]*';
        } else if (c === '?') {
            re += '[^/]';
        } else if (c === '[') {
            const j = seg.indexOf(']', i + 1);
            if (j < 0) {
                re += '\\[';
            } else {
                re += '[' + seg.slice(i + 1, j).replace(/^!/, '^').replace(/\\/g, '\\\\') + ']';
                i = j;
            }
        } else {
            re += c.replace(/[.+^${}()|\\]/g, '\\$&');
        }
    }
    return new RegExp('^' + re + '$');
}

// Files matching a glob (first search dir with matches, like clatex)
function globFigures(docDir, pattern) {
    const segs = pattern.split('/').filter((s) => s.length);
    const walk = (dir, i) => {
        if (i === segs.length) {
            return isFile(dir) ? [dir] : [];
        }
        if (!hasGlob(segs[i])) {
            return walk(path.join(dir, segs[i]), i + 1);
        }
        let names;
        try {
            names = fs.readdirSync(dir);
        } catch (e) {
            return [];
        }
        const re = globRegex(segs[i]);
        return names.filter((n) => re.test(n) && !n.startsWith('.'))
            .flatMap((n) => walk(path.join(dir, n), i + 1));
    };
    for (const base of BASES) {
        const found = walk(path.join(docDir, base), 0)
            .filter((f) => IMG_EXT.includes(path.extname(f).toLowerCase()));
        if (found.length) {
            return found;
        }
    }
    return [];
}

// ---------------------------------------------------------------- completions

const completionProvider = {
    provideCompletionItems(doc, pos) {
        const before = doc.lineAt(pos.line).text.slice(0, pos.character);
        const m = reFigure.exec(before) || reFor.exec(before);
        if (!m || before.length < m[1].length + 1) {
            return undefined;
        }
        const tok = /(\S*)$/.exec(before)[1];
        if (tok.includes('=') || tok.includes('{')) {
            return undefined;
        }
        const slash = tok.lastIndexOf('/');
        const dirPart = tok.slice(0, slash + 1);
        const range = new vscode.Range(pos.line, pos.character - (tok.length - slash - 1), pos.line, pos.character);
        const docDir = path.dirname(doc.uri.fsPath);

        const items = new Map();
        for (const base of BASES) {
            const dir = path.join(docDir, base, dirPart);
            let entries;
            try {
                entries = fs.readdirSync(dir, { withFileTypes: true });
            } catch (e) {
                continue;
            }
            for (const ent of entries) {
                const name = ent.name;
                if (name.startsWith('.') || SKIP_DIRS.has(name) || items.has(name)) {
                    continue;
                }
                let folder = ent.isDirectory();
                if (ent.isSymbolicLink()) {
                    folder = isDir(path.join(dir, name));
                }
                if (!folder && !IMG_EXT.includes(path.extname(name).toLowerCase())) {
                    continue;
                }
                const item = new vscode.CompletionItem(folder ? name + '/' : name,
                    folder ? vscode.CompletionItemKind.Folder : vscode.CompletionItemKind.File);
                item.range = range;
                item.detail = base ? `${base}/${dirPart}${name}` : undefined;
                // folders first
                item.sortText = (folder ? '0' : '1') + name;
                if (folder) {
                    item.command = { command: 'editor.action.triggerSuggest', title: '' };
                }
                items.set(name, item);
            }
        }
        return [...items.values()];
    },
};

// ---------------------------------------------------------------- links, hover

const linkProvider = {
    provideDocumentLinks(doc) {
        const docDir = path.dirname(doc.uri.fsPath);
        const links = [];
        for (const [i, text] of slLines(doc.getText())) {
            for (const t of figureTokens(text)) {
                if (hasGlob(t.text)) {
                    continue;
                }
                const r = resolveFigure(docDir, t.text);
                if (r) {
                    const link = new vscode.DocumentLink(new vscode.Range(i, t.start, i, t.end), vscode.Uri.file(r.abs));
                    link.tooltip = path.relative(docDir, r.abs);
                    links.push(link);
                }
            }
        }
        return links;
    },
};

const hoverProvider = {
    provideHover(doc, pos) {
        const t = figureTokens(doc.lineAt(pos.line).text)
            .find((t) => t.start <= pos.character && pos.character <= t.end);
        if (!t) {
            return undefined;
        }
        const docDir = path.dirname(doc.uri.fsPath);
        const files = hasGlob(t.text) ? globFigures(docDir, t.text) : [resolveFigure(docDir, t.text)].filter(Boolean).map((r) => r.abs);
        if (!files.length) {
            return undefined;
        }
        const md = new vscode.MarkdownString();
        md.supportHtml = true;
        for (const f of files.slice(0, 12)) {
            const rel = toPosix(path.relative(docDir, f));
            if (['.png', '.jpg', '.jpeg'].includes(path.extname(f).toLowerCase())) {
                md.appendMarkdown(`<img src="${vscode.Uri.file(f).toString()}" width="300"/>\n\n`);
            }
            md.appendMarkdown(`\`${rel}\`\n\n`);
        }
        if (files.length > 12) {
            md.appendMarkdown(`... ${files.length - 12} more\n`);
        }
        return new vscode.Hover(md, new vscode.Range(pos.line, t.start, pos.line, t.end));
    },
};

// ---------------------------------------------------------------- diagnostics

let diagnostics;
const timers = new Map();

function checkDocument(doc) {
    if (doc.languageId !== 'clatex-sl' || doc.uri.scheme !== 'file') {
        return;
    }
    const docDir = path.dirname(doc.uri.fsPath);
    const out = [];
    for (const [i, text] of slLines(doc.getText())) {
        for (const t of figureTokens(text)) {
            const ok = hasGlob(t.text) ? globFigures(docDir, t.text).length > 0 : resolveFigure(docDir, t.text) !== null;
            if (!ok) {
                const msg = hasGlob(t.text) ? `No figures match '${t.text}'` : `Figure not found: '${t.text}'`;
                const d = new vscode.Diagnostic(new vscode.Range(i, t.start, i, t.end), msg, vscode.DiagnosticSeverity.Warning);
                d.source = 'clatex';
                out.push(d);
            }
        }
    }
    diagnostics.set(doc.uri, out);
}

function scheduleCheck(doc, delay) {
    const key = doc.uri.toString();
    clearTimeout(timers.get(key));
    timers.set(key, setTimeout(() => {
        timers.delete(key);
        checkDocument(doc);
    }, delay));
}

function checkAll() {
    vscode.workspace.textDocuments.forEach((d) => scheduleCheck(d, 300));
}

// ---------------------------------------------------------------- rename / move

let pendingEdits = null;

async function slFiles() {
    const files = new Set();
    for (const uri of await vscode.workspace.findFiles('**/*.sl', '**/{.clatex,node_modules,.git}/**')) {
        files.add(uri.fsPath);
    }
    for (const doc of vscode.workspace.textDocuments) {
        if (doc.uri.scheme === 'file' && doc.uri.fsPath.endsWith('.sl')) {
            files.add(doc.uri.fsPath);
        }
    }
    return [...files];
}

function readText(file) {
    const doc = vscode.workspace.textDocuments.find((d) => d.uri.fsPath === file);
    if (doc) {
        return doc.getText();
    }
    try {
        return fs.readFileSync(file, 'utf-8');
    } catch (e) {
        return null;
    }
}

// Edits for the figure paths broken by the renames: [{file (new path), range, text}]
async function computeEdits(renames) {
    const moves = renames.map((r) => ({ from: r.oldUri.fsPath, to: r.newUri.fsPath }));
    const mv = (p) => {
        for (const m of moves) {
            if (p === m.from) {
                return m.to;
            }
            if (p.startsWith(m.from + path.sep)) {
                return m.to + p.slice(m.from.length);
            }
        }
        return p;
    };

    const edits = [];
    for (const file of await slFiles()) {
        const text = readText(file);
        if (text === null) {
            continue;
        }
        const oldDir = path.dirname(file);
        const newFile = mv(file);
        const newDir = path.dirname(newFile);
        for (const [i, line] of slLines(text)) {
            for (const t of figureTokens(line)) {
                if (hasGlob(t.text)) {
                    continue;
                }
                const r = resolveFigure(oldDir, t.text);
                if (!r) {
                    continue;
                }
                const absNew = mv(r.abs);
                if (absNew === r.abs && newDir === oldDir) {
                    continue;
                }
                const baseDir = path.join(newDir, r.base);
                let rel = r.base && absNew.startsWith(baseDir + path.sep)
                    ? path.relative(baseDir, absNew) : path.relative(newDir, absNew);
                rel = toPosix(rel);
                if (r.ext && path.extname(rel) === r.ext) {
                    rel = rel.slice(0, -r.ext.length);  // it was written without extension
                }
                if (rel !== t.text) {
                    edits.push({ file: newFile, range: new vscode.Range(i, t.start, i, t.end), text: rel });
                }
            }
        }
    }
    return edits;
}

async function onWillRename(e) {
    if (cfg().get('updateFiguresOnFileMove', 'prompt') === 'never') {
        return;
    }
    // the figures must be resolved before they are moved: delay the rename until done
    pendingEdits = computeEdits(e.files).catch(() => []);
    e.waitUntil(pendingEdits.then(() => undefined));
}

async function onDidRename() {
    if (!pendingEdits) {
        return;
    }
    const edits = await pendingEdits;
    pendingEdits = null;
    if (!edits.length) {
        return;
    }
    const nfiles = new Set(edits.map((e) => e.file)).size;
    const mode = cfg().get('updateFiguresOnFileMove', 'prompt');
    if (mode === 'prompt') {
        const msg = `clatex: update ${edits.length} figure path(s) in ${nfiles} .sl file(s)?`;
        const pick = await vscode.window.showInformationMessage(msg, 'Yes', 'No', 'Always', 'Never');
        if (pick === 'Always' || pick === 'Never') {
            await cfg().update('updateFiguresOnFileMove', pick.toLowerCase(), vscode.ConfigurationTarget.Global);
        }
        if (pick !== 'Yes' && pick !== 'Always') {
            return;
        }
    }
    const we = new vscode.WorkspaceEdit();
    for (const e of edits) {
        we.replace(vscode.Uri.file(e.file), e.range, e.text);
    }
    await vscode.workspace.applyEdit(we);
    checkAll();
}

// ----------------------------------------------------------------

function activate(context) {
    const sel = { language: 'clatex-sl', scheme: 'file' };
    diagnostics = vscode.languages.createDiagnosticCollection('clatex');
    context.subscriptions.push(
        diagnostics,
        vscode.languages.registerCompletionItemProvider(sel, completionProvider, '/'),
        vscode.languages.registerDocumentLinkProvider(sel, linkProvider),
        vscode.languages.registerHoverProvider(sel, hoverProvider),
        vscode.workspace.onDidOpenTextDocument((d) => scheduleCheck(d, 0)),
        vscode.workspace.onDidChangeTextDocument((e) => scheduleCheck(e.document, 600)),
        vscode.workspace.onDidSaveTextDocument((d) => scheduleCheck(d, 0)),
        vscode.workspace.onDidCloseTextDocument((d) => diagnostics.delete(d.uri)),
        vscode.window.onDidChangeWindowState((s) => s.focused && checkAll()),
        vscode.workspace.onDidCreateFiles(checkAll),
        vscode.workspace.onDidDeleteFiles(checkAll),
        vscode.workspace.onWillRenameFiles(onWillRename),
        vscode.workspace.onDidRenameFiles(onDidRename),
    );
    checkAll();
}

module.exports = { activate, computeEdits, resolveFigure, globFigures, figureTokens };
