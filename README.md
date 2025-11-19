# Educ360_Projeto_Final

Camada Ouro — Dados para Disponibilização	

Ler o arquivo em CSV e XLSX
Calcular indicadores e métricas de produtividade, exemplos:	
Percentual de tarefas reabertas	
Tempo médio por tarefa / equipe / cliente	
Total de horas registradas por tipo de tarefa	
Ranking de clientes mais demandantes	
	
Regra	Colunas afetadas
1 - Identicar percentual de Tarefas Reabertas  (Sim/Nao) 	Tarefas Reabertas
    1.1 Quem é o responsável (Reabertas=SIM)	Tarefas Reabertas , Responsavel (para)
	
2 - Tempo entre entrega desejada x entrega fechada (SLA)	S - Q (a resposta virá tipo 1,94 então multplique por 24 para receber o total de horas 46,xxx)
3 - Esforco estimado (%) olhando >100% e <30% (permitir ajuste tipo 40%) - Tambem destacar outliers	Coluna X
	
Tempo Total e Medio por tipo de Tarefa (usar campo Fechada em S)	G e V - Media não considerar 0 
	
Distancia entre dias (usar DESEJADA  Q X FECHADA S)	Q e S
Tempo Total e Medio por Cliente (usar campo Fechada em S)	S e V - Media não considerar 0 
