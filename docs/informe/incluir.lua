-- Filtro de pandoc: inserta fragmentos REALES del repositorio en los bloques de código.
-- Uso en el Markdown:  ```{.sparql incluir="consultas/01-x.rq" desde="PREFIX"}
--   incluir = ruta desde la raíz del proyecto; desde = primera línea que empieza por ese texto;
--   lineas = "a-b" (1-based, tras aplicar desde no; son líneas del archivo original).
-- Antepone una línea «Fuente: ruta, líneas a-b» para que el fragmento sea trazable.
function CodeBlock(el)
  local ruta = el.attributes["incluir"]
  if not ruta then return nil end
  local f = io.open(ruta, "r")
  if not f then error("No existe el archivo a incluir: " .. ruta) end
  local lineas = {}
  for l in f:lines() do lineas[#lineas + 1] = l end
  f:close()
  local a, b = 1, #lineas
  local rango = el.attributes["lineas"]
  if rango then
    local x, y = rango:match("^(%d+)-(%d+)$")
    a, b = tonumber(x), tonumber(y)
  end
  local desde = el.attributes["desde"]
  if desde then
    for i = a, b do
      if lineas[i]:sub(1, #desde) == desde then a = i; break end
    end
  end
  local salida = {}
  for i = a, math.min(b, #lineas) do salida[#salida + 1] = lineas[i] end
  el.text = table.concat(salida, "\n")
  el.attributes["incluir"], el.attributes["lineas"], el.attributes["desde"] = nil, nil, nil
  local cap = pandoc.Para({ pandoc.Emph({ pandoc.Str("Fuente: "), pandoc.Code(ruta),
    pandoc.Str(", líneas " .. a .. "-" .. math.min(b, #lineas) .. ".") }) })
  cap = pandoc.Div({ cap }, pandoc.Attr("", { "fuente" }))
  return { cap, el }
end
