import { useCallback, useEffect, useId, useRef, useState, type KeyboardEvent, type ReactNode } from 'react'
import { Check, ChevronDown } from 'lucide-react'

// Single-select dropdown used in the trip brief instead of native <select>.
// The native popup is drawn by the OS with square corners and system type,
// which broke the journal styling. Keyboard: arrows/Home/End move, Enter or
// Space picks, Escape or Tab closes, a letter jumps to the next match.

export interface ListboxOption<T extends string | number> {
  value: T
  label: string
  hint?: string
}

interface ListboxProps<T extends string | number> {
  id: string
  value: T
  options: ListboxOption<T>[]
  onChange: (value: T) => void
  icon?: ReactNode
  labelledBy?: string
}

export function Listbox<T extends string | number>({ id, value, options, onChange, icon, labelledBy }: ListboxProps<T>) {
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const rootRef = useRef<HTMLDivElement>(null)
  const buttonRef = useRef<HTMLButtonElement>(null)
  const listRef = useRef<HTMLUListElement>(null)
  const listId = useId()

  const selectedIndex = Math.max(0, options.findIndex((o) => o.value === value))
  const selected = options[selectedIndex]

  const close = useCallback(() => setOpen(false), [])

  useEffect(() => {
    if (!open) return
    setActive(selectedIndex)
    const onPointer = (e: MouseEvent | TouchEvent) => {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) close()
    }
    document.addEventListener('mousedown', onPointer)
    document.addEventListener('touchstart', onPointer)
    return () => {
      document.removeEventListener('mousedown', onPointer)
      document.removeEventListener('touchstart', onPointer)
    }
  }, [open, selectedIndex, close])

  useEffect(() => {
    if (!open) return
    listRef.current?.querySelector<HTMLElement>(`[data-index="${active}"]`)?.scrollIntoView?.({ block: 'nearest' })
  }, [active, open])

  function pick(index: number) {
    const option = options[index]
    if (!option) return
    setOpen(false)
    buttonRef.current?.focus()
    onChange(option.value)
  }

  function onKeyDown(e: KeyboardEvent) {
    if (!open) {
      if (['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(e.key)) {
        e.preventDefault()
        setOpen(true)
      }
      return
    }
    switch (e.key) {
      case 'ArrowDown': e.preventDefault(); setActive((i) => Math.min(options.length - 1, i + 1)); break
      case 'ArrowUp': e.preventDefault(); setActive((i) => Math.max(0, i - 1)); break
      case 'Home': e.preventDefault(); setActive(0); break
      case 'End': e.preventDefault(); setActive(options.length - 1); break
      case 'Enter':
      case ' ': e.preventDefault(); pick(active); break
      case 'Escape': e.preventDefault(); close(); break
      case 'Tab': close(); break
      default:
        if (e.key.length === 1 && /\S/.test(e.key)) {
          const ch = e.key.toLowerCase()
          for (let k = 1; k <= options.length; k++) {
            const idx = (active + k) % options.length
            if (options[idx].label.toLowerCase().startsWith(ch)) { setActive(idx); break }
          }
        }
    }
  }

  return (
    <div ref={rootRef} className={`listbox ${open ? 'is-open' : ''}`}>
      <button
        ref={buttonRef}
        id={id}
        type="button"
        className="input-wrap listbox-trigger"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={open ? listId : undefined}
        aria-labelledby={labelledBy ? `${labelledBy} ${id}` : undefined}
        onClick={() => setOpen((o) => !o)}
        onKeyDown={onKeyDown}
      >
        {icon}
        <span className="listbox-value">
          {selected?.label}
          {selected?.hint && <small>{selected.hint}</small>}
        </span>
        <ChevronDown size={16} className="listbox-chevron" aria-hidden="true" />
      </button>

      {open && (
        <ul
          ref={listRef}
          id={listId}
          role="listbox"
          tabIndex={-1}
          aria-labelledby={labelledBy}
          aria-activedescendant={`${listId}-${active}`}
          className="listbox-popup"
        >
          {options.map((option, index) => {
            const isSelected = option.value === value
            return (
              <li
                key={String(option.value)}
                id={`${listId}-${index}`}
                data-index={index}
                role="option"
                aria-selected={isSelected}
                className={`listbox-option ${index === active ? 'is-active' : ''} ${isSelected ? 'is-selected' : ''}`}
                onMouseEnter={() => setActive(index)}
                onClick={() => pick(index)}
              >
                <span>
                  {option.label}
                  {option.hint && <small>{option.hint}</small>}
                </span>
                {isSelected && <Check size={15} aria-hidden="true" />}
              </li>
            )
          })}
        </ul>
      )}
    </div>
  )
}
