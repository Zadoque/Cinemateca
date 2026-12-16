export const norm = (value: unknown) => String(value ?? '')
  .normalize('NFD').replace(/\p{Diacritic}/gu, '').toLocaleLowerCase('pt-BR')
