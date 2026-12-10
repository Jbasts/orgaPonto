// Mapa simples de onde marcaram: a cerca no centro e os pontos em metros (dx leste, dy norte),
// como o servidor calculou. Pontos muito longe ficam presos na borda.
const L = 600;
const A = 260;
const CX = L / 2;
const CY = A / 2;
const RAIO_PX = 90;

export default function MapaPainel({ mapa }) {
  if (!mapa?.local) {
    return <div className="adm-vazio">Nenhum local cadastrado.</div>;
  }
  const escala = RAIO_PX / Math.max(mapa.local.raio_m, 1);
  const pontos = mapa.pontos.map((p, i) => {
    const x = Math.min(L - 8, Math.max(8, CX + p.dx_m * escala));
    const y = Math.min(A - 8, Math.max(8, CY - p.dy_m * escala));
    return { ...p, x, y, i };
  });
  return (
    <svg className="adm-mapa" viewBox={`0 0 ${L} ${A}`} role="img"
      aria-label={`Mapa de ${mapa.local.nome} com ${mapa.pontos.length} marcações`}>
      <rect width={L} height={A} fill="#f6f8fa" />
      {[75, 150, 225, 300, 375, 450, 525].map((x) => (
        <line key={`v${x}`} x1={x} x2={x} y1={0} y2={A} stroke="#e8ecf1" />
      ))}
      {[65, 195].map((y) => <line key={`h${y}`} x1={0} x2={L} y1={y} y2={y} stroke="#e8ecf1" />)}
      <rect x={0} y={CY + 18} width={L} height={20} fill="#fff" stroke="#e1e6ec" />
      <rect x={CX + 40} y={0} width={20} height={A} fill="#fff" stroke="#e1e6ec" />
      <circle cx={CX} cy={CY} r={RAIO_PX} fill="rgba(206,160,108,.14)" stroke="#cea06c"
        strokeWidth={2} strokeDasharray="6 5" />
      <g transform={`translate(${CX} ${CY - 14})`}>
        <path d="M0 14 C-4 8 -11 3 -11 -4 A11 11 0 1 1 11 -4 C11 3 4 8 0 14Z" fill="#263a4e" />
        <circle r={4} cy={-4} fill="#fff" />
      </g>
      {pontos.map((p) => (
        <circle key={p.i} cx={p.x} cy={p.y} r={6}
          fill={p.dentro ? "#2e9e6b" : p.tipo === "TENTATIVA" ? "#c8463d" : "#c98a1b"}
          stroke="#fff" strokeWidth={2}>
          <title>{`${p.nome} · ${p.tipo === "TENTATIVA" ? "tentativa bloqueada" : "marcou"} às ${p.horario}`}</title>
        </circle>
      ))}
    </svg>
  );
}
