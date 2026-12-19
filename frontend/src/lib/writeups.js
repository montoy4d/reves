// Estructuras iniciales de los write-ups: solo un punto de partida, se borra lo que no sirva.
const fence = '```';

export function labStarter(p, flags = []) {
  const fl = flags.length ? flags.map((f) => `- **${f.name}**${f.description ? `: ${f.description}` : ''}`).join('\n') : '- user\n- root';
  const info = [p.platform, p.difficulty, p.os_name].filter(Boolean).join(' · ');
  return `## Resumen
${info ? `${info}. ` : ''}En una o dos líneas: qué era y cómo se resolvió.

## Reconocimiento
${fence}bash
nmap -sC -sV -p- 10.10.10.10
${fence}

## Acceso inicial

## Escalada de privilegios

## Flags
${fl}

## Lo aprendido
`;
}

export function envStarter() {
  return `## Objetivo
Qué querías probar y por qué.

## Entorno
Sistemas, versiones y cómo está montado.

## Pruebas realizadas

## Hallazgos

## Remediación

## Conclusiones
`;
}

export function ctfEventStarter(p, stats) {
  return `## El evento
${p.platform || 'CTF'}${p.team ? ` · equipo ${p.team}` : ''}${p.ranking ? ` · posición ${p.ranking}` : ''}.

## Resultado
${stats ? `${stats.solved} de ${stats.total} retos resueltos · ${stats.points} puntos.` : ''}

## Lo aprendido
`;
}

export function challengeStarter(c, cat) {
  return `## El reto
${cat ? `**${cat}**` : ''}${c.points ? ` · ${c.points} puntos` : ''}${c.target ? ` · \`${c.target}\`` : ''}

## Análisis

## Solución
${fence}bash

${fence}

## Flag
${c.flag ? `\`${c.flag}\`` : ''}
`;
}
