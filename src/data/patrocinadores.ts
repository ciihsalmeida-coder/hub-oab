// Kit dos patrocinadores: cada um recebe um link secreto (/patrocinador/<slug>-<token>) com as fotos
// em que a marca aparece. As fotos ficam em public/patrocinio/fotos (NN.jpg = 2400 px, NN-mini.jpg).

export type FotoPatrocinio = { arquivo: string; legenda: string };

export type Patrocinador = {
  slug: string;
  token: string;
  nome: string;
  cota: string;
  logo: string;
  fotos: FotoPatrocinio[];
  destaque?: string; // ação própria da marca no evento (ex.: sacolas)
};

// Fotos comuns a todas as cotas: faixa de marcas no palco e no backdrop.
export const FOTOS_GERAIS: FotoPatrocinio[] = [
  { arquivo: "03", legenda: "Backdrop de fotos do congresso, com a faixa de marcas" },
  { arquivo: "01", legenda: "Palco da abertura, com a faixa de marcas no telão" },
  { arquivo: "04", legenda: "Participantes no backdrop, com a faixa de marcas" },
];

export const PATROCINADORES: Patrocinador[] = [
  {
    slug: "portonave",
    token: "28d881cd6379",
    nome: "Portonave",
    cota: "Patrocinador Diamante",
    logo: "/patrocinio/logos/portonave.png",
    destaque: "Sacolas da Portonave em todos os lugares da plenária",
    fotos: [
      { arquivo: "10", legenda: "Totem dos patrocinadores Diamante, ao lado do palco" },
      { arquivo: "d-diamante", legenda: "Sua marca na faixa de patrocinadores do backdrop (detalhe)" },
      { arquivo: "19", legenda: "Sacola da Portonave entregue em cada lugar da plenária" },
      { arquivo: "20", legenda: "Plenária com as sacolas da Portonave" },
      ...FOTOS_GERAIS,
    ],
  },
];

export function buscarPatrocinador(codigo: string) {
  return PATROCINADORES.find((p) => `${p.slug}-${p.token}` === codigo) ?? null;
}
