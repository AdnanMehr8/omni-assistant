// Slash command popup for the Chat composer.
// Triggered when the composer text starts with `/`.

import React from 'react';
import { Filter } from 'lucide-react';
import type { SlashCommandSpec } from '../types';

interface Props {
  query: string;
  commands: SlashCommandSpec[];
  selectedIndex: number;
  onSelect: (cmd: SlashCommandSpec) => void;
  onHover: (idx: number) => void;
}

export function SlashPopup({ query, commands, selectedIndex, onSelect, onHover }: Props) {
  if (commands.length === 0) return null;
  return (
    <div className="slash-popup">
      <div className="slash-popup-header">
        <Filter size={12} />
        <span>Commands ({commands.length})</span>
      </div>
      <ul className="slash-popup-list">
        {commands.slice(0, 8).map((cmd, i) => (
          <li
            key={cmd.id}
            className={`slash-popup-item ${i === selectedIndex ? 'active' : ''}`}
            onMouseDown={(e) => { e.preventDefault(); onSelect(cmd); }}
            onMouseEnter={() => onHover(i)}
          >
            <div className="slash-popup-label">{cmd.label}</div>
            <div className="slash-popup-desc">{cmd.description}</div>
            {cmd.category && <div className="slash-popup-cat">{cmd.category}</div>}
          </li>
        ))}
      </ul>
    </div>
  );
}
