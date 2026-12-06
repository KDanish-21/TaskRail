import frappeUIPreset, { content as frappeUIContent } from 'frappe-ui/tailwind'

export default {
  presets: [frappeUIPreset],
  // Tailwind v3 does not merge `content` from a preset, so frappe-ui's own
  // source globs have to be listed here or its components render unstyled.
  content: [...frappeUIContent, './index.html', './src/**/*.{vue,js,ts}'],
}
