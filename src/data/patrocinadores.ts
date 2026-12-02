// Kit dos patrocinadores: cada um recebe um link secreto (/patrocinador/<slug>-<token>) com as fotos
// em que a marca aparece. As fotos ficam em public/patrocinio/fotos (NN.jpg = 2400 px, NN-mini.jpg).

export type FotoPatrocinio = { arquivo: string; legenda: string; largo?: boolean };

export type Patrocinador = {
  slug: string;
  token: string;
  nome: string;
  cota: string;
  logo: string;
  fotos: FotoPatrocinio[];
  destaque?: string; // ação própria da marca no evento (ex.: sacolas)
  video?: string; // nome do arquivo em public/patrocinio/videos (sem extensão)
};

// Fotos comuns a todas as cotas: faixa de marcas no palco e no backdrop.
export const FOTOS_GERAIS: FotoPatrocinio[] = [
  { arquivo: "backdrop", legenda: "Backdrop de fotos do congresso, com a faixa de patrocinadores" },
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
      { arquivo: "faixa", legenda: "Faixa de patrocinadores do backdrop: Portonave entre os patrocinadores Diamante", largo: true },
      { arquivo: "19", legenda: "Sacola da Portonave entregue em cada lugar da plenária" },
      { arquivo: "20", legenda: "Plenária com as sacolas da Portonave" },
      ...FOTOS_GERAIS,
    ],
  },
  {
    slug: "portos-de-imbituba-e-laguna",
    token: "ee34edae6212",
    nome: "Portos de Imbituba e Laguna",
    cota: "Patrocinador Bronze",
    logo: "/patrocinio/logos/portos-de-imbituba-e-laguna.png",
    video: "portos-de-imbituba-e-laguna",
    fotos: [
      { arquivo: "13", legenda: "Totem dos patrocinadores Bronze, ao lado do palco" },
      { arquivo: "faixa", legenda: "Faixa de patrocinadores do backdrop: Portos de Imbituba e Laguna entre os patrocinadores Bronze", largo: true },
      ...FOTOS_GERAIS,
    ],
  },
];

export function buscarPatrocinador(codigo: string) {
  return PATROCINADORES.find((p) => `${p.slug}-${p.token}` === codigo) ?? null;
}
