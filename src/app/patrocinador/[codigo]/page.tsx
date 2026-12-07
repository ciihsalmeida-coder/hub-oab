import { notFound } from "next/navigation";
import { Salvar } from "@/components/Botoes";
import { Assinatura, FaixaLocal, MzenTopo, SeloMzen } from "@/components/Marca";
import { MarqueComissoes } from "@/components/MarqueComissoes";
import { buscarPatrocinador, VIDEOS_URL } from "@/data/patrocinadores";
import { buscarRepresentantes } from "@/lib/patrocinio";

export const revalidate = 300;

// Kit do patrocinador: link secreto com as fotos em que a marca aparece no congresso.
export default async function KitPatrocinador({
  params,
}: {
  params: Promise<{ codigo: string }>;
}) {
  const { codigo } = await params;
  const p = buscarPatrocinador(codigo);
  if (!p) notFound();
  const reps = await buscarRepresentantes(p.representantes ?? []);

  return (
    <main>
      <header className="ceu-mar px-4 pt-6 pb-8">
        <div className="relative mx-auto max-w-3xl">
          <MzenTopo />
          <Assinatura />
          <p className="mt-8 text-xs font-extrabold tracking-[0.2em] text-wine uppercase">
            {p.cota}
          </p>
          <div className="mt-3 inline-flex rounded-2xl bg-white px-5 py-4 shadow-sm">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={p.logo} alt={p.nome} className="h-14 w-auto max-w-[220px] object-contain" />
          </div>
          <h1 className="mt-4 text-3xl leading-tight font-extrabold text-navy">
            Obrigado, {p.nome}!
          </h1>
          <p className="mt-2 max-w-md font-medium text-navy/80">
            Sua marca esteve presente no XIV Congresso Nacional de Direito Marítimo, Portuário e
            Aduaneiro. Reunimos aqui os registros dessa presença, em alta resolução, para você usar
            como quiser.
          </p>
          <div className="h-16" />
        </div>
      </header>
      <FaixaLocal />

      <div className="mx-auto max-w-3xl space-y-10 px-4 py-8">
        <section className="grid grid-cols-3 gap-3">
          {[
            ["3 dias", "de congresso"],
            ["10", "painéis"],
            ["59", "palestrantes"],
          ].map(([n, t]) => (
            <div key={t} className="rounded-2xl border border-line bg-card p-4 text-center">
              <p className="text-2xl font-extrabold text-navy">{n}</p>
              <p className="text-xs text-muted">{t}</p>
            </div>
          ))}
        </section>

        <section className="rounded-2xl border border-line bg-card p-5">
          <h2 className="text-sm font-extrabold tracking-[0.15em] text-navy uppercase">
            No palco, ao lado da sua marca
          </h2>
          <ul className="mt-3 space-y-2 text-sm leading-snug">
            <li><strong>Amyr Klink</strong>, navegador, na palestra de abertura</li>
            <li><strong>Frederico Carvalho Dias</strong>, diretor-geral da ANTAQ</li>
            <li><strong>Juliano Mandelli</strong>, presidente da OAB/SC</li>
            <li><strong>Marcus Vinicius Furtado Coêlho</strong>, ex-presidente nacional da OAB</li>
            <li>Diretores da ANTAQ, desembargadores e lideranças do setor portuário e aduaneiro</li>
          </ul>
        </section>

        {reps.length > 0 && (
          <section>
            <h2 className="text-sm font-extrabold tracking-[0.15em] text-navy uppercase">
              {reps.length > 1 ? "Seus representantes no palco" : "Seu representante no palco"}
            </h2>
            <div className="mt-3 space-y-4">
              {reps.map((r) => (
                <article key={r.slug} className="overflow-hidden rounded-2xl border border-line bg-card">
                  <div className="flex items-center gap-3 p-4">
                    {r.foto_url && (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={r.foto_url} alt="" className="h-14 w-14 shrink-0 rounded-full object-cover" />
                    )}
                    <div className="min-w-0">
                      <p className="font-extrabold text-navy">{r.nome}</p>
                      <p className="text-xs text-muted">{r.cargo}</p>
                      {r.painel && (
                        <p className="mt-1 text-xs font-semibold text-wine">
                          {r.painel.numero ? `Painel ${r.painel.numero}: ` : ""}
                          {r.painel.titulo}
                        </p>
                      )}
                    </div>
                  </div>
                  {r.falas.map((f) => (
                    <blockquote key={f.id} className="border-t border-line px-4 py-3 text-sm leading-snug font-semibold">
                      “{f.texto}”
                    </blockquote>
                  ))}
                  {r.cortes.length > 0 && (
                    <div className="flex snap-x gap-3 overflow-x-auto border-t border-line p-4">
                      {r.cortes.map((c) => (
                        <figure key={c.id} className="w-48 shrink-0 snap-start">
                          <video
                            src={c.video_web_url ?? c.video_url!}
                            poster={c.capa_url ?? undefined}
                            controls
                            playsInline
                            preload="none"
                            className="aspect-[9/16] w-full rounded-xl bg-navy object-cover"
                          />
                          <figcaption className="mt-2 text-xs leading-tight font-bold">{c.titulo}</figcaption>
                          <Salvar
                            url={c.video_url}
                            titulo={c.titulo}
                            tipo="video"
                            evento="baixou_video"
                            alvo={`patrocinador-${p.slug}`}
                            className="mt-2"
                          />
                        </figure>
                      ))}
                    </div>
                  )}
                  {r.fotos.length > 0 && (
                    <div className="grid grid-cols-2 gap-2 border-t border-line p-4 sm:grid-cols-4">
                      {r.fotos.map((f) => (
                        <a key={f.id} href={f.url} target="_blank" rel="noreferrer" className="block overflow-hidden rounded-xl bg-fog">
                          {/* eslint-disable-next-line @next/next/no-img-element */}
                          <img src={f.miniatura_url ?? f.url} alt={`Foto de ${r.nome} no congresso`} loading="lazy" className="block aspect-square w-full object-cover" />
                        </a>
                      ))}
                    </div>
                  )}
                </article>
              ))}
            </div>
          </section>
        )}

        {p.destaque && (
          <p className="rounded-2xl bg-navy p-4 text-center font-semibold text-white">
            Destaque: {p.destaque}
          </p>
        )}

        {p.video && (
          <section>
            <h2 className="text-sm font-extrabold tracking-[0.15em] text-navy uppercase">
              Vídeo da sua marca no congresso
            </h2>
            <div className="mt-3 overflow-hidden rounded-2xl bg-card shadow-sm">
              <video
                src={`${VIDEOS_URL}/${p.video}.mp4`}
                poster={`${VIDEOS_URL}/${p.video}.jpg`}
                controls
                playsInline
                preload="metadata"
                className="aspect-video w-full bg-navy"
              />
              <div className="p-3">
                <Salvar
                  url={`${VIDEOS_URL}/${p.video}.mp4`}
                  titulo={`${p.nome} - congresso OAB`}
                  tipo="video"
                  evento="baixou_video"
                  alvo={`patrocinador-${p.slug}`}
                />
              </div>
            </div>
          </section>
        )}

        <section>
          <h2 className="text-sm font-extrabold tracking-[0.15em] text-navy uppercase">
            Sua marca no congresso
          </h2>
          <p className="mt-1 text-sm text-muted">
            Toque em baixar para salvar cada foto em alta resolução.
          </p>
          <div className="mt-3 grid items-start gap-4 sm:grid-cols-2">
            {p.fotos.map((f) => (
              <figure
                key={f.arquivo}
                className={`overflow-hidden rounded-2xl bg-card shadow-sm ${f.largo ? "sm:col-span-2" : ""}`}
              >
                <a href={`/patrocinio/fotos/${f.arquivo}.jpg`} target="_blank" rel="noreferrer">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={`/patrocinio/fotos/${f.arquivo}-mini.jpg`}
                    alt={f.legenda}
                    loading="lazy"
                    className={`block w-full object-contain ${f.largo ? "bg-white" : "max-h-[480px] bg-navy"}`}
                  />
                </a>
                <figcaption className="p-3">
                  <p className="text-sm leading-snug font-semibold">{f.legenda}</p>
                  <Salvar
                    url={`/patrocinio/fotos/${f.arquivo}.jpg`}
                    titulo={`${p.nome} - congresso OAB - ${f.arquivo}`}
                    tipo="imagem"
                    evento="baixou_foto"
                    alvo={`patrocinador-${p.slug}`}
                    className="mt-3"
                  />
                </figcaption>
              </figure>
            ))}
          </div>
        </section>

        <MarqueComissoes texto="Ao postar, marque as comissões organizadoras:" />

        <div className="flex flex-col items-center gap-2 rounded-2xl bg-navy p-5 text-center">
          <SeloMzen texto="Cobertura produzida por" />
          <p className="text-xs text-white/60">Cobertura audiovisual e tecnologia Mzen</p>
        </div>
      </div>
    </main>
  );
}
