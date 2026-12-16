export interface SharedList {
  name: string
  ids: string[]
}
export type ShareMode = 'whatsapp' | 'copy'
export interface ShareListProps {
  favorites: ReadonlySet<string>
}
export interface ShareNameDialogProps {
  busy: boolean
  error: string | null
  mode: ShareMode
  onSubmit: (name: string) => void
  onClose: () => void
}
export interface SharedListPageProps { token: string }
