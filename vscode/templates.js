// Templates of the .sl syntax (templates.json: VS Code snippet bodies):
// completions at the start of a line and the 'clatex: Insert template' list.
const vscode = require('vscode');
const templates = require('./templates.json');

// Is the line inside a ``` block or a @python block? (no .sl syntax there)
function inCode(doc, line) {
    let code = false;
    let python = false;
    for (let i = 0; i < line; i++) {
        const st = doc.lineAt(i).text.trim();
        if (st.startsWith('```')) {
            code = !code;
        } else if (!code && st === '@python') {
            python = true;
        } else if (!code && st === '@end') {
            python = false;
        }
    }
    return code || python;
}

const completionProvider = {
    provideCompletionItems(doc, pos) {
        // only a word at the start of the line: not while writing text
        const m = /^(\s*)[A-Za-z]*$/.exec(doc.lineAt(pos.line).text.slice(0, pos.character));
        if (!m || inCode(doc, pos.line)) {
            return undefined;
        }
        const range = new vscode.Range(pos.line, m[1].length, pos.line, pos.character);
        return Object.entries(templates).map(([name, t]) => {
            const item = new vscode.CompletionItem({ label: name, description: t.detail },
                vscode.CompletionItemKind.Snippet);
            item.insertText = new vscode.SnippetString(t.body.join('\n'));
            item.range = range;
            item.detail = `clatex: ${t.label}`;
            item.documentation = new vscode.MarkdownString().appendCodeblock(t.detail);
            if (t.figures) {
                item.command = { command: 'editor.action.triggerSuggest', title: '' };
            }
            return item;
        });
    },
};

// name: insert this template, without the list
async function insertTemplate(name) {
    const editor = vscode.window.activeTextEditor;
    if (!editor || editor.document.languageId !== 'clatex-sl') {
        vscode.window.showWarningMessage('clatex: the active editor is not a .sl file');
        return;
    }
    let t = templates[name];
    if (!t) {
        const pick = await vscode.window.showQuickPick(
            Object.values(templates).map((x) => ({ label: `Add ${x.label}`, description: x.detail, t: x })),
            { placeHolder: 'Template to insert', matchOnDescription: true });
        if (!pick) {
            return;
        }
        t = pick.t;
    }
    // on a line with text: insert it below
    const line = editor.document.lineAt(editor.selection.active.line);
    const body = t.body.join('\n');
    if (line.isEmptyOrWhitespace) {
        await editor.insertSnippet(new vscode.SnippetString(body), line.range);
    } else {
        await editor.insertSnippet(new vscode.SnippetString('\n' + body), line.range.end);
    }
    if (t.figures) {
        await vscode.commands.executeCommand('editor.action.triggerSuggest');
    }
}

function activate(context) {
    context.subscriptions.push(
        vscode.languages.registerCompletionItemProvider({ language: 'clatex-sl' }, completionProvider),
        vscode.commands.registerCommand('clatex.insertTemplate', insertTemplate),
    );
}

module.exports = { activate };
