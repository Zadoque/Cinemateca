import type { FilterSelectProps } from '../../types/component-props.ts'
export default function FilterSelect({ label, value, options, onChange }: FilterSelectProps) {
  return (
    <label className="grid min-w-0 gap-1.5 text-sm font-medium text-stone-300">
      {label}
      <select value={value} onChange={event => onChange(event.target.value)} className="min-h-12 w-full min-w-0 rounded-lg border border-white/15 bg-[#1e222b] px-3 text-base text-stone-100 focus-visible:outline-2 focus-visible:outline-[#edbd75]">
        {options.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
      </select>
    </label>
  )
}
