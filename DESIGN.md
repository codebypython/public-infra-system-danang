# Civic GIS Slate/Blue

**Project:** `public-infra-system-danang`  
**Scope:** Public portal, operations dashboard, GIS maps, asset records, analytics, and administration.

## 1. Single Source of Truth

`DESIGN.md` defines visual and interaction rules. Root-level `tokens.json` defines canonical values. Together they are the single source of truth for the interface.

- Reference semantic tokens rather than duplicating palette literals in components.
- Generate or map CSS custom properties from `tokens.json`; expose the same semantics through Tailwind utilities.
- Resolve theme-dependent values for MapLibre GL and Recharts from the active palette.
- Change tokens and their documented usage together. Do not maintain independent component palettes.

## 2. Visual principles

- Prioritize geographic context, operational clarity, and readable civic information.
- Use opaque surfaces, restrained borders, consistent spacing, and clear hierarchy.
- Zero decorative emoji. Use Lucide icons with accessible names where required.
- Zero glassmorphism. No backdrop blur, translucent application panels, or frosted overlays.
- Avoid ornamental gradients, excessive shadows, neon effects, and unnecessary animation.
- Reserve color for hierarchy, actions, selection, and meaningful operational status.

## 3. Color system

| Semantic token | Light | Dark |
|---|---|---|
| `background` | `#F8FAFC` | `#121214` |
| `surface` | `#FFFFFF` | `#16161A` |
| `surfaceRaised` | `#F1F5F9` | `#202026` |
| `primary` | `#0284C7` | `#38BDF8` |
| `primaryHover` | `#0369A1` | `#7DD3FC` |
| `onPrimary` | `#020617` | `#020617` |
| `text` | `#0F172A` | `#F1F5F9` |
| `textMuted` | `#475569` | `#94A3B8` |
| `link` | `#0369A1` | `#38BDF8` |
| `border` | `#CBD5E1` | `#3F3F46` |
| `borderStrong` | `#64748B` | `#71717A` |
| `focus` | `#0369A1` | `#38BDF8` |
| `success` | `#166534` | `#4ADE80` |
| `warning` | `#92400E` | `#FBBF24` |
| `danger` | `#B91C1C` | `#F87171` |
| `info` | `#075985` | `#7DD3FC` |

Use `primary` for selected features and prominent controls. Use `link` for normal-size interactive text. Do not assume white text passes contrast on the light primary blue. Use `onPrimary` on primary fills; use `#FFFFFF` via the light `surface` token on light `primaryHover` fills.

Use `border` for decorative separation only. Use `borderStrong` for essential control boundaries. Status colors require accompanying text, icons, shapes, or patterns.

Respect system theme preference on first visit and persist explicit user selection. Apply the selected theme consistently to dialogs, menus, charts, and map controls.

## 4. Typography and layout

- Use a system sans-serif stack with full Vietnamese diacritic support. Use monospace for identifiers, coordinates, and machine-readable values.
- Default body size: 16px with 24px line height. Compact tables: 14px with 20px line height. Reserve 12px for supplementary metadata.
- Use medium or semibold labels and semibold headings. Avoid dense uppercase text.
- Use tabular numerals for KPI values and aligned numeric columns.
- Follow the 4px spacing scale and shared radius tokens. Prefer 8px panel corners and 6px control corners.
- Keep desktop maps and supporting panels independently usable. On narrow screens, stack content or provide an accessible panel switcher.
- Preserve readable content at 200% zoom. Allow horizontal scrolling only where intrinsically necessary, such as large spatial views and data tables.

## 5. GIS and operational components

- Keep the basemap visually subordinate to infrastructure features.
- Provide a persistent legend, labeled layer controls, visible selection, and an accessible reset-view action.
- Differentiate infrastructure categories and risk levels with symbols or line patterns as well as color.
- Use contrasting feature outlines or halos where basemap colors vary. Validate contrast against representative map tiles.
- Pair map interactions with a keyboard-accessible list or table offering equivalent record details and actions.
- Synchronize selected records between map and list without unexpectedly moving keyboard focus.
- Show KPI units, reporting periods, and data freshness. Distinguish unavailable data from zero.
- Give charts descriptive titles, explicit units, and accessible summaries or tabular alternatives.

## 6. Four boundary states

Every asynchronous map layer, table, chart, KPI panel, and record view must implement all four states.

| State | Required behavior |
|---|---|
| Loading | Reserve layout space, show a restrained skeleton or progress indicator, and expose `aria-busy` or a status message. |
| Empty | Explain why no records are available and offer an appropriate next action, such as clearing filters. |
| Error | Explain the failure in plain language, preserve user input, and offer retry or another recovery action. |
| Success | Render validated data, relevant units, timestamps, and available actions. |

Offline or stale data is an explicitly labeled condition within the applicable state. Never show fabricated values, an endless spinner, or a blank map as a substitute for state handling.

## 7. Accessibility — WCAG 2.1 AA

- Maintain at least 4.5:1 contrast for normal text and 3:1 for large text.
- Maintain at least 3:1 contrast for essential graphical objects, control boundaries, and focus indicators against adjacent colors.
- Provide visible keyboard focus using a 2px focus ring with a 2px offset. Do not remove focus outlines without an equivalent replacement.
- Support logical tab order, keyboard operation, skip links, dialog focus containment, and focus restoration.
- Use semantic landmarks, heading hierarchy, explicit form labels, and programmatically associated validation messages.
- Announce important asynchronous updates without repeatedly interrupting assistive technology users.
- Prefer 44px interactive targets. Provide adequate spacing for compact map and table controls.
- Respect reduced-motion preferences. Do not require animation, dragging, hover, or color perception to complete essential tasks.
- Set the correct document language and preserve Vietnamese names and diacritics.

## 8. Review checklist

A UI change is complete only when both themes, all four boundary states, keyboard navigation, zoom, responsive layouts, and rendered contrast have been checked. Confirm token parity, accessible alternatives for spatial data, and the absence of decorative emoji and glassmorphism.