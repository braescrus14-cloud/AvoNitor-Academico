/**
 * Valores del formulario de alta o cambio de una bomba y lo que se envía a `POST
 * /water/pumps` o `PATCH /water/pumps/{id}`. Los topes y la regla de la red los valida el
 * core; aquí solo se arma la petición y se avisa lo evidente antes de enviar.
 */

/**
 * Valores iniciales: los de la bomba al cambiarla o, en un alta, un pozo que riega el nodo
 * que se está viendo.
 *
 * @param {object | undefined} pump Elemento de `GET /water/pumps`.
 * @param {string | undefined} nodeId
 */
export function initialPumpValues(pump, nodeId) {
  if (!pump) {
    return {
      name: '',
      sourceKind: 'well',
      capacityL: '',
      flowLpm: '',
      nodeIds: nodeId ? [nodeId] : [],
    };
  }
  return {
    name: pump.name,
    sourceKind: pump.source_kind,
    capacityL: pump.source_capacity_l == null ? '' : String(pump.source_capacity_l),
    flowLpm: pump.max_flow_lpm == null ? '' : String(pump.max_flow_lpm),
    nodeIds: pump.node_ids,
  };
}

const toNumber = (text) => (text === '' ? null : Number(text));

/**
 * Errores a la vista: nombre vacío o un número que no es positivo.
 *
 * @param {{ name: string, sourceKind?: string, capacityL: string, flowLpm: string }} values
 * @returns {{ name?: string, capacityL?: string, flowLpm?: string }}
 */
export function pumpFormErrors(values) {
  const errors = {};
  if (!values.name.trim()) errors.name = 'Escriba un nombre.';
  // En la red la capacidad no se ve ni se envía.
  const fields = values.sourceKind === 'network' ? ['flowLpm'] : ['capacityL', 'flowLpm'];
  for (const field of fields) {
    const value = toNumber(values[field]);
    if (value !== null && !(value > 0)) errors[field] = 'Debe ser mayor que 0.';
  }
  return errors;
}

/**
 * Cuerpo de la petición. La red no lleva capacidad; un cambio no envía el tipo de fuente,
 * que no se puede cambiar.
 *
 * @param {{ name: string, sourceKind: string, capacityL: string, flowLpm: string, nodeIds: string[] }} values
 * @param {boolean} isNew
 */
export function pumpPayload(values, isNew) {
  const body = {
    name: values.name.trim(),
    source_capacity_l: values.sourceKind === 'network' ? null : toNumber(values.capacityL),
    max_flow_lpm: toNumber(values.flowLpm),
    node_ids: values.nodeIds,
  };
  return isNew ? { ...body, source_kind: values.sourceKind } : body;
}
