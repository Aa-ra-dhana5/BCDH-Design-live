# Bryzant Brand Guidelines

Design system inspired by [UNVRS](https://www.unvrs.com) - minimal, sophisticated, light theme.

## Color Palette

### Backgrounds
| Token | Value | Usage |
|-------|-------|-------|
| `--bg-dark` | `#f5f5f5` | Page background |
| `--bg-primary` | `#ffffff` | Cards, modals |
| `--bg-secondary` | `#fafafa` | Subtle sections |
| `--bg-elevated` | `#f8f8f8` | Hover states |

### Text
| Token | Value | Usage |
|-------|-------|-------|
| `--text-primary` | `#212121` | Headlines, body |
| `--text-secondary` | `rgba(33,33,33,0.7)` | Secondary text |
| `--text-muted` | `rgba(33,33,33,0.5)` | Labels, captions |

### Accent
| Token | Value | Usage |
|-------|-------|-------|
| `--primary` | `#10b981` | Success states only |
| `--danger` | `#dc2626` | Error states |
| `--warning` | `#f59e0b` | Warning states |

### Borders
| Token | Value |
|-------|-------|
| `--border` | `#e5e5e5` |
| `--border-light` | `#ebebeb` |

## Typography

- **Font**: Inter, system sans-serif
- **Headlines**: 600-700 weight, tight letter-spacing
- **Body**: 400-500 weight
- **Labels**: 10-11px, uppercase, 0.5px letter-spacing

## Design Principles

### 1. Minimal
- No decorative elements (gradients, glows, shadows)
- No emojis in UI (data content only)
- Single accent color (green for success)
- Maximum whitespace

### 2. Sharp
- No border-radius (0px on all elements)
- 1px borders only
- Clean geometric forms

### 3. Monochrome
- Black text on white background
- Grey for secondary elements
- Color only for semantic meaning (success/error)

### 4. Typography-first
- Hierarchy through size and weight only
- Uppercase labels for categories
- Generous line-height (1.6)

## Component Patterns

### Buttons
```css
/* Primary - dark, solid */
.btn-primary {
    background: #212121;
    color: #ffffff;
    border: none;
}

/* Secondary - transparent, bordered */
.btn-secondary {
    background: transparent;
    color: #212121;
    border: 1px solid #e5e5e5;
}
```

### Cards
```css
.card {
    background: #ffffff;
    border: 1px solid #e5e5e5;
    border-radius: 0;
    padding: 20px;
}
```

### Inputs
```css
.input {
    border: none;
    border-bottom: 1px solid #e5e5e5;
    background: transparent;
    padding: 12px 0;
}
```

### Labels/Badges
```css
.badge {
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: rgba(33,33,33,0.5);
    border-bottom: 1px solid #e5e5e5;
}
```

## Don'ts

- No rounded corners (border-radius: 0)
- No colored badges (use grey text only)
- No emoji icons (text labels only)
- No gradient backgrounds
- No glow/shadow effects
- No decorative animations (no pulse, no shimmer)
- No multiple accent colors
- No colored stars or scores (use grey)
- No colored links (use grey with underline)

## Reference

- [UNVRS Events Calendar](https://www.unvrs.com/events-calendar)
- [UNVRS VIP Tables](https://www.unvrs.com/vip-tables)
