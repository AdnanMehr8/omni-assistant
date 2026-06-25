// Extensions view — marketplace placeholder listing the languages Monaco supports out of the box.

import React from 'react';
import { Puzzle } from 'lucide-react';

const LANGUAGES = [
  { name: 'TypeScript / JavaScript', desc: 'Bundled with Monaco — syntax + intellisense via TS worker.' },
  { name: 'Python',                  desc: 'Syntax highlight bundled; LSP not included by default.' },
  { name: 'JSON',                    desc: 'Bundled with Monaco.' },
  { name: 'HTML / CSS / SCSS / LESS', desc: 'Bundled with Monaco.' },
  { name: 'Markdown',                desc: 'Bundled with Monaco; preview via `Open Preview`.' },
  { name: 'Rust / Go / C / C++',     desc: 'Syntax highlight bundled.' },
  { name: 'YAML / TOML',             desc: 'Syntax highlight bundled.' },
  { name: 'Shell / PowerShell',      desc: 'Syntax highlight bundled.' },
  { name: 'SQL',                     desc: 'Syntax highlight bundled.' },
];

export function ExtensionsView() {
  return (
    <div className="view view-extensions">
      <div className="view-header"><span>Extensions (bundled)</span></div>
      <div className="view-body">
        {LANGUAGES.map(l => (
          <div key={l.name} className="ext-row">
            <Puzzle size={14} />
            <div>
              <div className="ext-name">{l.name}</div>
              <div className="ext-desc muted">{l.desc}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
