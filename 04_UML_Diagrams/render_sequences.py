"""Generate two SVG sequence diagrams for the command-line entry point."""
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
WIDTH = 950
NAMES = ('Developer', 'CLI', 'CodeAnalyzer', 'Python ast', 'SmellDetector', 'ReportGenerator')
XS = [76 + 159*i for i in range(len(NAMES))]

def render(filename, messages, final_note=None):
    height = 105 + 43 * len(messages)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}">',
           '<defs><marker id="arrow" markerWidth="9" markerHeight="8" refX="8" refY="4" orient="auto"><path d="M0 0 L9 4 L0 8 Z" fill="#315369"/></marker></defs>',
           '<rect width="100%" height="100%" fill="white"/>',
           '<g font-family="Liberation Sans, sans-serif" fill="#183248">']
    for name, x in zip(NAMES, XS):
        out.append(f'<rect x="{x-72}" y="12" width="144" height="35" rx="4" fill="#eef4f9" stroke="#4a647d"/>')
        out.append(f'<text x="{x}" y="34" text-anchor="middle" font-size="15" font-weight="bold">{name}</text>')
        out.append(f'<line x1="{x}" y1="47" x2="{x}" y2="{height-26}" stroke="#8c9ba7" stroke-dasharray="5 4"/>')
    for i,(a,b,caption,reply) in enumerate(messages):
        x1,x2=XS[a],XS[b]
        y=83+43*i
        dashed = ' stroke-dasharray="6 4"' if reply else ''
        out.append(f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="#315369" stroke-width="1.35" marker-end="url(#arrow)"{dashed}/>')
        x = (x1 + x2) // 2
        width = 8 * len(caption)
        out.append(f'<rect x="{x-width/2}" y="{y-22}" width="{width}" height="19" fill="white"/>')
        out.append(f'<text x="{x}" y="{y-7}" text-anchor="middle" font-size="15">{escape(caption)}</text>')
    if final_note:
        out.append(f'<text x="478" y="{height-9}" text-anchor="middle" font-size="13">{escape(final_note)}</text>')
    out.append('</g></svg>')
    (ROOT/filename).write_text('\n'.join(out))

render('03_sequence_success.svg', [
    (0,1,'path and options',False),
    (1,2,'analyze_file(path)',False),
    (2,3,'parse(source)',False),
    (3,2,'AST',True),
    (2,4,'detect(tree, config) for each detector',False),
    (4,2,'findings',True),
    (2,1,'sorted AnalysisResult',True),
    (1,5,'as_text(result) or as_json(result)',False),
    (5,1,'formatted report',True),
    (1,0,'print or save',True),
])
render('03_sequence_invalid.svg', [
    (0,1,'path to invalid Python',False),
    (1,2,'analyze_file(path)',False),
    (2,3,'parse(source)',False),
    (3,2,'SyntaxError',True),
    (2,1,'ValueError',True),
    (1,0,'error and exit 2',True),
], 'This path assumes a readable .py file containing invalid Python syntax.')
