# Manifiesto Agile for Agents

**Las personas dirigen. Los agentes ejecutan. La política gobierna. La evidencia verifica.**

Hoy el software lo construyen equipos donde la mayor parte de la ejecución la hacen agentes. El
Manifiesto Ágil suponía que cada integrante era una persona que se organiza sola, recuerda la
conversación y dice «listo» con honestidad. Los agentes pueden hacer buena parte del trabajo, pero no
guardan la intención de una sesión a otra, no se les puede pedir cuentas y su «terminado» es solo
una afirmación.

Conservamos lo que Agile hizo bien: software que funciona, colaboración con quienes lo necesitan y
respuesta al cambio. Cambiamos lo que daba por sentado.

## Valores

Con este trabajo hemos aprendido a valorar:

- **La intención y los resultados** por sobre las secuencias de pasos prescritas
- **La evidencia** por sobre las declaraciones de «terminado»
- **Los contratos durables** por sobre las conversaciones efímeras
- **Los límites que se aplican** por sobre la supervisión continua
- **La verificación independiente** por sobre la autoevaluación
- **El flujo por dependencias** por sobre los timeboxes fijos

Es decir, aunque valoramos los elementos de la derecha, valoramos más los de la izquierda.

## Principios

1. Nuestra mayor prioridad es el resultado que las personas pidieron, demostrado con evidencia y
   entregado dentro del presupuesto que fijaron.
2. Las personas son dueñas de la intención, del riesgo y del release. Los agentes son dueños de la
   ejecución, dentro de la autoridad que las personas les delegan.
3. El trabajo parte de una intención escrita: resultado, alcance, lo que queda fuera, restricciones
   y el verification contract que decidirá si está terminado. Ambos existen antes de ejecutar.
4. Nadie acepta su propio trabajo. Quien produce un cambio no escribe ni ve las pruebas de
   aceptación ocultas que lo juzgan, y el rigor de la revisión independiente crece con el riesgo.
5. La autoridad se delega de forma explícita y se angosta al pasar hacia abajo. Nunca se amplía.
6. Una regla que no se aplica en el momento de la acción es una sugerencia. Las instrucciones
   orientan a los agentes; la política en el borde de la acción los gobierna.
7. La evidencia queda atada a la revisión exacta de la intención y al artefacto exacto que juzga.
   Si cualquiera de los dos cambia, la evidencia vence.
8. Evidencia faltante, desconocida, vencida o ambigua significa no. Las excepciones son explícitas,
   tienen una persona responsable y vencen.
9. Todo intento cuesta, incluidos los fallidos y los reintentos. El trabajo se detiene cuando se
   acaba su presupuesto.
10. Aceptar no es hacer el *release*, y el *release* no es lograr el resultado. Los resultados se revisan después
    de la entrega, y lo que falla en producción se sigue hasta la capability y el objetivo a los que
    servía, para que el próximo cambio sobre ellos se haga con más cuidado.
11. Los métodos sobreviven a las herramientas. Los contratos se llevan de un modelo o runtime a
    otro, y cada runtime declara qué garantías aplica, cuáles emula y cuáles no tiene.
12. El proceso aprende de forma continua de lo que efectivamente pasó, y sus cambios se exigen con
    la misma evidencia que los cambios al producto.

## Lo que este manifiesto no es

- No es un nuevo set de ceremonias. Los equipos mantienen la cadencia de planificación y revisión
  que les sirve a las personas; los agentes no necesitan sprints.
- No reemplaza la gestión de producto, el modelado de dominio, el desarrollo guiado por
  especificaciones, DevSecOps ni ninguna herramienta. Describe cómo se combinan cuando los agentes
  ejecutan.
- No afirma que funcione. Cada principio es una hipótesis por probar; ver
  la investigación.

El método completo está en [method/](method/README.md) (en inglés). El núcleo normativo, para quien
construye herramientas, está en [spec/CORE.md](spec/CORE.md).
