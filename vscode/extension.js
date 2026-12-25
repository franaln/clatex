// clatex-sl: compile .sl slides with clatex on save and show the PDF beside the editor.
const vscode = require('vscode');
const cp = require('child_process');
const path = require('path');
const fs = require('fs');
const figures = require('./figures');
const preview = require('./preview');
const templates = require('./templates');

let output;
let status;
const running = new Map();   // file -> child process
const pending = new Set();   // files saved again while compiling

function cfg() {
    return vscode.workspace.getConfiguration('clatex');
}

function pdfPath(file) {
    return path.join(path.dirname(file), path.basename(file, path.extname(file)) + '.pdf');
}

// VS Code launched from the desktop may not see the PATH set in .bashrc
function findClatex() {
    const exe = cfg().get('path', 'clatex');
    if (exe !== 'clatex') {
        return exe;
    }
    const home = process.env.HOME || '';
    const dirs = (process.env.PATH || '').split(path.delimiter)
        .concat([path.join(home, 'bins'), path.join(home, 'bin'), path.join(home, '.local', 'bin')]);
    for (const d of dirs) {
        const p = path.join(d, 'clatex');
        if (d && fs.existsSync(p)) {
            return p;
        }
    }
    return exe;
}

function stripAnsi(s) {
    return s.replace(/\x1b\[[0-9;]*m/g, '');
}

function setStatus(icon, text, tooltip) {
    status.text = `$(${icon}) ${text}`;
    status.tooltip = tooltip;
    status.show();
}

function previewOpen(pdf) {
    for (const group of vscode.window.tabGroups.all) {
        for (const tab of group.tabs) {
            const input = tab.input;
            if (input && input.uri && input.uri.fsPath === pdf) {
                return true;
            }
        }
    }
    return false;
}

function builtinViewer() {
    return cfg().get('previewViewer', 'clatex') === 'clatex';
}

async function showPreview(file, force) {
    const pdf = pdfPath(file);
    if (!fs.existsSync(pdf)) {
        if (force) {
            vscode.window.showWarningMessage(`clatex: ${path.basename(pdf)} does not exist yet`);
        }
        return;
    }
    if (builtinViewer()) {
        if (force || !preview.isOpen(file)) {
            preview.show(file, force);
        }
        return;
    }
    if (previewOpen(pdf) && !force) {
        return;  // the pdf viewer reloads by itself when the file changes
    }
    const uri = vscode.Uri.file(pdf);
    const opts = { viewColumn: vscode.ViewColumn.Beside, preserveFocus: true };
    const editor = vscode.window.activeTextEditor;  // where the focus is now
    try {
        await vscode.commands.executeCommand('vscode.openWith', uri, 'pdf.preview', opts);
    } catch (e) {
        // no 'vscode-pdf' (tomoki1207.pdf) extension: let VS Code pick a viewer
        await vscode.commands.executeCommand('vscode.open', uri, opts);
    }
    // custom editors ignore preserveFocus: give the focus back to the editor
    if (editor && !force) {
        await vscode.window.showTextDocument(editor.document, {
            viewColumn: editor.viewColumn, selection: editor.selection, preserveFocus: false });
    }
}

function compile(file, force) {
    if (running.has(file)) {
        pending.add(file);
        return;
    }

    const exe = findClatex();
    const args = [...cfg().get('args', [])];
    if (force) {
        args.push('-f');
    }
    args.push(path.basename(file));

    const name = path.basename(file);
    output.appendLine(`\n[${new Date().toLocaleTimeString()}] ${exe} ${args.join(' ')}`);
    setStatus('sync~spin', 'clatex', `Compiling ${name}`);

    const t0 = Date.now();
    const child = cp.spawn(exe, args, { cwd: path.dirname(file), env: process.env });
    running.set(file, child);

    let raw = '';
    const collect = (d) => {
        raw += d.toString();
        output.append(stripAnsi(d.toString()));
    };
    child.stdout.on('data', collect);
    child.stderr.on('data', collect);

    child.on('error', (err) => {
        running.delete(file);
        setStatus('error', 'clatex', String(err));
        vscode.window.showErrorMessage(`clatex: cannot run '${exe}' (${err.message}). Set "clatex.path".`);
    });

    child.on('close', async (code) => {
        running.delete(file);
        const secs = ((Date.now() - t0) / 1000).toFixed(1);
        // clatex prints errors in red (\033[0;31m)
        const errors = raw.split('\n').filter((l) => l.includes('\x1b[0;31m')).map(stripAnsi);

        if (code === 0) {
            setStatus('check', 'clatex', `${name} compiled in ${secs}s`);
            preview.refresh(file);
            if (cfg().get('openPreview', true)) {
                await showPreview(file, false);
            }
        } else {
            setStatus('error', 'clatex', `${name} failed (${secs}s)`);
            const msg = errors.length ? errors[0].trim() : `compilation of ${name} failed`;
            const pick = await vscode.window.showErrorMessage(`clatex: ${msg}`, 'Show output');
            if (pick) {
                output.show(true);
            }
        }

        if (pending.delete(file)) {
            compile(file, false);
        }
    });
}

function activeSlides() {
    const ed = vscode.window.activeTextEditor;
    if (ed && ed.document.languageId === 'clatex-sl') {
        return ed.document;
    }
    vscode.window.showWarningMessage('clatex: the active editor is not a .sl file');
    return undefined;
}

function activate(context) {
    output = vscode.window.createOutputChannel('clatex');
    status = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 0);
    status.command = 'clatex.showOutput';
    setStatus('file-pdf', 'clatex', 'clatex: show output');

    figures.activate(context);
    preview.activate(context);
    templates.activate(context);

    context.subscriptions.push(
        output,
        status,
        vscode.workspace.onDidSaveTextDocument((doc) => {
            if (doc.languageId === 'clatex-sl' && cfg().get('compileOnSave', true)) {
                compile(doc.uri.fsPath, false);
            }
        }),
        vscode.commands.registerCommand('clatex.compile', async () => {
            const doc = activeSlides();
            if (doc) {
                await doc.save();
                compile(doc.uri.fsPath, true);
            }
        }),
        vscode.commands.registerCommand('clatex.preview', async () => {
            const doc = activeSlides();
            if (!doc) {
                return;
            }
            if (fs.existsSync(pdfPath(doc.uri.fsPath))) {
                await showPreview(doc.uri.fsPath, true);
            } else {
                compile(doc.uri.fsPath, true);  // the preview opens when it finishes
            }
        }),
        vscode.commands.registerCommand('clatex.showOutput', () => output.show(true)),
        { dispose: () => running.forEach((c) => c.kill()) },
    );
}

function deactivate() {}

module.exports = { activate, deactivate };
