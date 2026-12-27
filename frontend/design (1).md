# Arvo ERP: Design System

Status: proposal until approved. `AGENTS.md`, `plan.md` and approved ADRs take priority.

## 1. Principles
- Quiet and document-first: tables, forms and numbers come before decoration.
- One primary action per screen.
- Always show where the user is (organization, branch) and what state a record is in.
- Never show invented data. No fake charts, totals or success messages.

## 2. Color tokens (light theme only in V1)
| Token | Value | Use |
|---|---|---|
| canvas | #F7F8F9 | page and sidebar background |
| surface | #FFFFFF | tables, forms, dialogs |
| ink | #1F2328 | main text |
| muted | #5C646D | secondary text |
| line | #E3E6E8 | decorative borders and dividers |
| control | #868E96 | input and checkbox borders |
| accent | #0F5E63 | primary button, links, active menu, focus ring |
| success | #1E7A46 | completed states |
| warning | #9A6200 | waiting or partial states |
| danger | #B42318 | errors, destructive actions |

Components use tokens only, never raw hex values.

## 3. Type
- Inter, with Noto Sans Kannada and system sans-serif fallback.
- Page title 22px/600, section title 16px/600, body and table 14px/400, helper 12px.
- Inputs are 16px on small screens.
- Money and quantities use tabular numbers and align right.
- Sentence case everywhere.

## 4. Spacing and shape
- Scale: 4, 8, 12, 16, 24, 32.
- Radius 6px. Borders instead of shadows; shadows only on menus and dialogs.
- Table row 40px. Touch targets at least 44px on phones.

## 5. Layout
Desktop: 240px sidebar, 56px top bar (organization, branch, search, user menu), content area.
Phone: bottom tabs (Home, Tasks, Stock, Activity, More), cards instead of wide tables, sticky bottom action.

```
+----------+-------------------------------------+
| Sidebar  | Org / Branch     Search      User   |
|          +-------------------------------------+
| Home     | Page title           [Main action]  |
| Sales    | Status tabs                         |
| Stock    | Search and filters                  |
| ...      | Table                               |
|          | Pagination                          |
+----------+-------------------------------------+
```

## 6. Components
| Component | Rules |
|---|---|
| AppShell | Menu comes from enabled modules and permissions |
| PageHeader | Title, optional status, one primary action |
| DataTable | Server pagination, sorting and filters; numbers right; row opens detail |
| FormField | Visible label, helper text, error below the field |
| StatusBadge | Text plus color; single mapping file from API states |
| MoneyText | INR, Indian grouping; formats API decimal strings without float math |
| DocumentTrail | Linked steps with done, partial, current and pending states; only from API links |
| LineEditor | Keyboard entry, Enter adds a line, cards on phones |
| ConfirmDialog | States action, record, amount and consequence |
| Feedback | Skeleton, empty, error, denied, conflict |

`DocumentTrail` is the one distinctive element:
`Quote - Order - Dispatch (6 of 10) - Invoice - Payment`

## 7. Required states
| State | Behaviour |
|---|---|
| Loading | Skeleton in the final layout |
| Empty | Say what is missing and offer the next permitted action |
| Error | Plain explanation, retry, request ID |
| Denied | Say access is missing; reveal no record data |
| Conflict (409) | Keep the user's input, show what changed, offer reload |
| Processing | Disable the action and show progress |
| Success | Only after the server confirms |

## 8. Writing
- Buttons name the action: "Confirm order", "Post invoice". Never "Submit".
- The same verb appears in the button, dialog and success message.
- Example: "Post invoice INV-0042 for ₹18,400.00? You can't edit it after posting."

## 9. Accessibility
WCAG 2.2 AA: keyboard access, visible focus, labelled fields, status never by color alone, reduced motion respected. Motion only in response to user actions.
