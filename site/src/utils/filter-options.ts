import type { FilterOption } from '../types/filters.ts'
export const options = (values: [string, string][]): FilterOption[] => values.map(([value,label]) => ({ value,label }))
export const ALL = {value:'',label:'Todos'}
export const LANGUAGES = options([['','Português ou espanhol'],['pt','Português (áudio ou legenda)'],['es','Espanhol (áudio ou legenda)'],['audio-pt','Áudio em português'],['audio-es','Áudio em espanhol'],['sub-pt','Legenda em português'],['sub-es','Legenda em espanhol']])
export const SORTS = options([['title','Título A–Z'],['rating','Melhor nota'],['year','Mais recentes']])
export const RATINGS = options([['','Qualquer'],['6','6 ou mais'],['7','7 ou mais'],['8','8 ou mais'],['9','9 ou mais']])
export const RUNTIMES = options([['','Qualquer'],['90','90 min'],['120','2 horas'],['180','3 horas']])
export const AVAILABILITY = options([['','Todas'],['internal','Assistir aqui (fonte autorizada)']])
