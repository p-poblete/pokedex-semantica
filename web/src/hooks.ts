import { useEffect, useState } from "react";

export type Estado<T> = { cargando: true } | { cargando: false; error: string } | { cargando: false; datos: T };

export function useCarga<T>(fn: () => Promise<T>, deps: unknown[]): Estado<T> {
  const [e, setE] = useState<Estado<T>>({ cargando: true });
  useEffect(() => {
    let vivo = true;
    setE({ cargando: true });
    fn().then((datos) => vivo && setE({ cargando: false, datos }),
      (x: Error) => vivo && setE({ cargando: false, error: x.message }));
    return () => { vivo = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return e;
}

export function useRuta(): string {
  const [r, setR] = useState(location.hash || "#/pokedex");
  useEffect(() => {
    const f = () => setR(location.hash || "#/pokedex");
    addEventListener("hashchange", f);
    return () => removeEventListener("hashchange", f);
  }, []);
  return r;
}
