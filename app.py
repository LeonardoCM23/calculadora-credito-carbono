from tkinter import *
from tkinter import ttk, messagebox
from datetime import datetime
from types import MappingProxyType
import threading

# ========== Utilidades ==========

def safe_float(entry_value):
    if isinstance(entry_value, str):
        entry_value = entry_value.replace(',', '.').strip()
    try:
        value = float(entry_value)
        if value > 1e7: return 0
        return max(value, 0)
    except Exception:
        return 0

def safe_int(entry_value):
    try:
        value = int(float(entry_value.replace(',', '.')))
        if value > 1e7: return 0
        return max(value, 0)
    except Exception:
        return 0

def validate_date(data_txt):
    try:
        dt = datetime.strptime(data_txt, "%d/%m/%Y")
        if dt > datetime.today():
            return False
        return True
    except Exception:
        return False

def plural(nome, quantidade):
    return nome + ("s" if quantidade != 1 else "")

# ========== Calculadora de Carbono ==========

class CarbonCalculator:
    def __init__(self):
        self.emission_factors = MappingProxyType({
            'Energia elétrica (kWh)': 0.083,
            'Gasolina (litro)': 2.27,
            'Diesel (litro)': 2.68,
            'Viagem de Avião (km)': 0.255,
            'Viagem de Carro (km)': 0.192
        })
        self.renovavel_factors = MappingProxyType({
            'Solar': 0.08,
            'Eólica': 0.05,
            'Hidrelétrica': 0.03
        })
        self.agricola_tipos = MappingProxyType({
            "Agricultura Orgânica": 0.13,
            "Agrofloresta": 0.30,
            "Plantio Direto": 0.15,
            "Integração Lavoura-Pecuária-Floresta": 0.22,
            "Pastagem Recuperada": 0.18
        })
        self.projects = MappingProxyType({
            'Reflorestamento': 55.00,
            'Energia Renovável': 42.00,
            'Captura Direta de Carbono': 105.00,
            'Manejo Agrícola Sustentável': 32.00
        })
        self.arvore_tipos = MappingProxyType({
            "Eucalipto": 0.3,
            "Ipê Amarelo": 0.18,
            "Mogno": 0.22,
            "Araucária": 0.14,
            "Castanheira": 0.35
        })

    def calcular(self, perfil, data_calculo, energia, gasolina, diesel, aviao, carro, projeto, extras_dict):
        res = {}
        if not validate_date(data_calculo):
            res['erro'] = "Data inválida. Use o formato dd/mm/aaaa até hoje."
            return res

        if not projeto or projeto not in self.projects:
            res['erro'] = "Selecione um projeto válido."
            return res

        projeto_price = self.projects.get(projeto, 0)
        if projeto_price <= 0:
            res['erro'] = f"Preço do projeto '{projeto}' não definido."
            return res

        if any(v > 1e7 for v in [energia, gasolina, diesel, aviao, carro]):
            res['erro'] = "Valores muito altos. Revise os dados."
            return res

        # Ajuste para perfis
        info_perfil = "Individual"
        energia_ajustada = energia
        gasolina_ajustada = gasolina
        diesel_ajustada = diesel
        aviao_ajustada = aviao
        carro_ajustada = carro
        if perfil == "Cidade":
            habitantes = extras_dict.get('habitantes', 1)
            energia_ajustada *= habitantes
            gasolina_ajustada *= habitantes
            diesel_ajustada *= habitantes
            aviao_ajustada *= habitantes
            carro_ajustada *= habitantes
            info_perfil = f"{habitantes} habitantes"
        elif perfil == "Frota":
            veiculos = extras_dict.get('veiculos', 1)
            carro_ajustada *= veiculos
            gasolina_ajustada *= veiculos
            diesel_ajustada *= veiculos
            info_perfil = f"{veiculos} veículos"
        elif perfil == "Jurídica":
            funcionarios = extras_dict.get('funcionarios', 1)
            energia_ajustada *= funcionarios
            info_perfil = f"{funcionarios} funcionários"

        info_adicional = info_perfil
        emissao_text = ""
        info_projeto = projeto
        total_price = 0

        # ----- Lógica de Cálculo -----
        if projeto == "Energia Renovável":
            if energia_ajustada <= 0:
                res['erro'] = "Informe o consumo de energia elétrica."
                return res
        if projeto == "Reflorestamento":
            if all(x <= 0 for x in [energia_ajustada, gasolina_ajustada, diesel_ajustada, aviao_ajustada, carro_ajustada]):
                res['erro'] = "Informe algum consumo para calcular a compensação."
                return res

        if projeto == "Manejo Agrícola Sustentável":
            unidade_energia_label = "Área agrícola (hectares):"
        else:
            unidade_energia_label = "Consumo de energia elétrica (kWh):"

        fator_info = ""
        if projeto == "Energia Renovável":
            tipo_renovavel = extras_dict.get('energia_renovavel', 'Solar')
            renovavel_factor = self.renovavel_factors.get(tipo_renovavel, 0.08)
            total_kg = energia_ajustada * renovavel_factor
            total_ton = round(total_kg / 1000, 2)
            if total_ton <= 0:
                res['erro'] = "Energia insuficiente para cálculo."
                return res
            credits_needed = round(total_ton, 2)
            energia_ano = energia_ajustada
            energia_mes = round(energia_ano / 12, 2)
            energia_dia = round(energia_ano / 365, 2)
            resultado_text = f"{energia_ano:.2f} kWh/ano | {energia_mes:.2f} kWh/mês | {energia_dia:.2f} kWh/dia"
            info_adicional += f" | {energia_ano:.2f} kWh de energia {tipo_renovavel}"
            fator_info = f"Compensação: {tipo_renovavel}: {renovavel_factor} kg CO₂e/kWh"
            info_projeto = f"Energia Renovável ({tipo_renovavel})"
            emissao_text = f"{total_ton:.2f} t CO₂e | {resultado_text}"

        elif projeto == "Reflorestamento":
            total_kg = (
                energia_ajustada * self.emission_factors['Energia elétrica (kWh)'] +
                gasolina_ajustada * self.emission_factors['Gasolina (litro)'] +
                diesel_ajustada * self.emission_factors['Diesel (litro)'] +
                aviao_ajustada * self.emission_factors['Viagem de Avião (km)'] +
                carro_ajustada * self.emission_factors['Viagem de Carro (km)']
            )
            total_ton = round(total_kg / 1000, 2)
            if total_ton <= 0:
                res['erro'] = "Você precisa informar valores para calcular créditos."
                return res
            credits_needed = round(total_ton, 2)
            tipo_arvore = extras_dict.get('tipo_arvore', 'Eucalipto')
            arvore_factor = self.arvore_tipos.get(tipo_arvore, 0.3)
            if arvore_factor <= 0:
                res["erro"] = "Tipo de árvore inválido."
                return res
            qtd_arvores = int((credits_needed / arvore_factor) + 0.999) if credits_needed > 0 else 0
            nome_plural_arv = plural(tipo_arvore, qtd_arvores)
            info_projeto = f"Reflorestamento ({qtd_arvores} {nome_plural_arv})"
            fator_info = "\n".join([f"{k}: {v} kg CO₂e/unidade" for k, v in self.emission_factors.items()])
            arvores_ano = qtd_arvores
            arvores_mes = round(qtd_arvores / 12, 2)
            arvores_dia = round(qtd_arvores / 365, 2)
            resultado_text = f"{arvores_ano} {nome_plural_arv}/ano | {arvores_mes}/mês | {arvores_dia}/dia"
            emissao_text = resultado_text

        elif projeto == "Captura Direta de Carbono":
            total_kg = (
                energia_ajustada * self.emission_factors['Energia elétrica (kWh)'] +
                gasolina_ajustada * self.emission_factors['Gasolina (litro)'] +
                diesel_ajustada * self.emission_factors['Diesel (litro)'] +
                aviao_ajustada * self.emission_factors['Viagem de Avião (km)'] +
                carro_ajustada * self.emission_factors['Viagem de Carro (km)']
            )
            total_ton = round(total_kg / 1000, 2)
            if total_ton <= 0:
                res['erro'] = "Você precisa informar valores para calcular créditos."
                return res
            credits_needed = round(total_ton, 2)
            co2_ano = total_ton
            co2_mes = round(total_ton / 12, 2)
            co2_dia = round(total_ton / 365, 2)
            resultado_text = f"{co2_ano:.2f} t CO₂e/ano | {co2_mes:.2f}/mês | {co2_dia:.2f}/dia"
            info_projeto = f"Captura Direta de Carbono ({co2_ano:.2f} ton/ano)"
            fator_info = "\n".join([f"{k}: {v} kg CO₂e/unidade" for k, v in self.emission_factors.items()])
            emissao_text = resultado_text

        elif projeto == "Manejo Agrícola Sustentável":
            tipo_manejo = extras_dict.get("tipo_manejo", "Agricultura Orgânica")
            hectares = energia_ajustada
            if hectares <= 0:
                res['erro'] = "Informe área em hectares."
                return res
            manejo_factor = self.agricola_tipos.get(tipo_manejo, 0.13)
            total_kg = hectares * manejo_factor * 1000
            total_ton = round(hectares * manejo_factor, 2)
            credits_needed = round(total_ton, 2)
            hectares_ano = hectares
            hectares_mes = round(hectares / 12, 2)
            hectares_dia = round(hectares / 365, 2)
            resultado_text = f"{hectares_ano:.2f} ha/ano | {hectares_mes:.2f} ha/mês | {hectares_dia:.2f} ha/dia"
            info_projeto = f"Manejo Agrícola Sustentável ({tipo_manejo})"
            info_adicional += f" | {hectares:.2f} ha de {tipo_manejo}"
            fator_info = f"{tipo_manejo}: {manejo_factor} t/ha/ano"
            emissao_text = resultado_text

        else:
            total_kg = (
                energia_ajustada * self.emission_factors['Energia elétrica (kWh)'] +
                gasolina_ajustada * self.emission_factors['Gasolina (litro)'] +
                diesel_ajustada * self.emission_factors['Diesel (litro)'] +
                aviao_ajustada * self.emission_factors['Viagem de Avião (km)'] +
                carro_ajustada * self.emission_factors['Viagem de Carro (km)']
            )
            total_ton = round(total_kg / 1000, 2)
            if total_ton <= 0:
                res['erro'] = "Você precisa informar valores para calcular créditos."
                return res
            credits_needed = round(total_ton, 2)
            fator_info = "\n".join([f"{k}: {v} kg CO₂e/unidade" for k, v in self.emission_factors.items()])
            resultado_text = f"{total_ton:.2f} t CO₂e"
            emissao_text = resultado_text

        total_price = round(projeto_price * credits_needed, 2)
        res['perfil'] = perfil
        res['info_adicional'] = info_adicional
        res['emissao_text'] = emissao_text
        res['credits_needed'] = credits_needed
        res['total_price'] = total_price
        res['info_projeto'] = info_projeto
        res['data_calculo'] = data_calculo
        res['fator_info'] = fator_info
        res['unidade_energia_label'] = unidade_energia_label
        return res

# ========== Interface Tkinter ==========

class Application:
    def __init__(self):
        # Inicia a janela principal (root) em tela cheia
        self.root = Tk()
        self.root.attributes("-fullscreen", True)
        # Permite que o usuário saia do modo tela cheia apertando ESC
        self.root.bind("<Escape>", self.exit_fullscreen)
        # Cria o objeto da calculadora com os fatores e lógica dos cálculos
        self.calculator = CarbonCalculator()
        # Monta a interface: título, frames, widgets, tabela de resultados e rodapé
        self.tela()
        self.frames_da_tela()
        self.widgets_frame1()
        self.lista_frame2()
        self.rodape_info()
        # Inicia o loop da interface gráfica
        self.root.mainloop()

    # Função para tirar o modo tela cheia (quando apertar ESC ou clicar no botão)
    def exit_fullscreen(self, event=None):
        self.root.attributes("-fullscreen", False)

    # Configura título da janela e cor de fundo
    def tela(self):
        self.root.title("Calculadora de Crédito de Carbono")
        self.root.configure(background='#1e3743')

    # Cria dois frames principais: área de entrada/dados e área de resultados
    def frames_da_tela(self):
        self.frame_1 = Frame(self.root, bd=4, bg='#dfe3ee', highlightbackground='#759fe6', highlightthickness=3)
        self.frame_1.place(relx=0.02, rely=0.02, relwidth=0.96, relheight=0.52)
        self.frame_2 = Frame(self.root, bd=4, bg='#dfe3ee', highlightbackground='#759fe6', highlightthickness=3)
        self.frame_2.place(relx=0.02, rely=0.56, relwidth=0.96, relheight=0.33)

        # Botão para sair do modo tela cheia
        self.bt_sairfs = Button(self.root, text="Sair tela cheia", command=self.exit_fullscreen)
        self.bt_sairfs.place(relx=0.92, rely=0.01, relwidth=0.06, relheight=0.05)
        # Botão para limpar todos os resultados e campos
        self.bt_limpar = Button(self.root, text="Limpar Resultados", command=self.limpar_tudo)
        self.bt_limpar.place(relx=0.85, rely=0.53, relwidth=0.13, relheight=0.04)

    # Monta todos os campos de entrada de dados
    def widgets_frame1(self):
        # Título principal
        self.lb_codigo = Label(
            self.frame_1, text="Calculadora de Crédito de Carbono",
            bg='#dfe3ee', fg='#107db2', font=("verdana", 18, "bold")
        )
        self.lb_codigo.place(relx=0.32, rely=0.03)
        # Parâmetros visuais para organizar os campos
        label_x = 0.07
        entry_x = 0.36
        largura_entry = 0.56
        altura_inicial = 0.16
        espacamento = 0.055

        # Campo de seleção de perfil (PF, Jurídica, Frota, Cidade)
        self.lb_perfil = Label(self.frame_1, text="Perfil do usuário:", bg='#dfe3ee', fg='#107db2')
        self.lb_perfil.place(relx=label_x, rely=altura_inicial)
        self.combo_perfil = ttk.Combobox(self.frame_1, font=('verdana', 10))
        self.combo_perfil['values'] = ['Pessoa Física', 'Jurídica', 'Frota', 'Cidade']
        self.combo_perfil.place(relx=entry_x, rely=altura_inicial, relwidth=largura_entry)
        self.combo_perfil.set("Pessoa Física")
        self.combo_perfil.bind("<<ComboboxSelected>>", self.update_profile_fields)

        # Campo para data do cálculo
        self.lb_data = Label(self.frame_1, text="Data do cálculo:", bg='#dfe3ee', fg='#107db2')
        self.lb_data.place(relx=label_x, rely=altura_inicial + espacamento)
        self.data_entry = Entry(self.frame_1, font=('verdana', 10))
        self.data_entry.place(relx=entry_x, rely=altura_inicial + espacamento, relwidth=largura_entry)
        self.data_entry.insert(0, datetime.today().strftime('%d/%m/%Y'))

        # Campos extras (habitantes, veículos, funcionários) aparecem conforme perfil escolhido
        self.lb_extra = Label(self.frame_1, text="", bg='#dfe3ee', fg='#107db2', font=("verdana", 10))
        self.lb_extra.place(relx=label_x, rely=altura_inicial + espacamento * 2)
        self.habitantes_entry = Entry(self.frame_1, font=('verdana', 10))
        self.veiculos_entry = Entry(self.frame_1, font=('verdana', 10))
        self.funcionarios_entry = Entry(self.frame_1, font=('verdana', 10))

        # Campos para consumos
        self.lb_energia = Label(self.frame_1, text="Consumo de energia elétrica (kWh):", bg='#dfe3ee', fg='#107db2')
        self.lb_energia.place(relx=label_x, rely=altura_inicial + espacamento * 3)
        self.energia_entry = Entry(self.frame_1, font=('verdana', 10))
        self.energia_entry.place(relx=entry_x, rely=altura_inicial + espacamento * 3, relwidth=largura_entry)

        self.lb_gasolina = Label(self.frame_1, text="Consumo de gasolina (litros):", bg='#dfe3ee', fg='#107db2')
        self.lb_gasolina.place(relx=label_x, rely=altura_inicial + espacamento * 4)
        self.gasolina_entry = Entry(self.frame_1, font=('verdana', 10))
        self.gasolina_entry.place(relx=entry_x, rely=altura_inicial + espacamento * 4, relwidth=largura_entry)

        self.lb_diesel = Label(self.frame_1, text="Consumo de diesel (litros):", bg='#dfe3ee', fg='#107db2')
        self.lb_diesel.place(relx=label_x, rely=altura_inicial + espacamento * 5)
        self.diesel_entry = Entry(self.frame_1, font=('verdana', 10))
        self.diesel_entry.place(relx=entry_x, rely=altura_inicial + espacamento * 5, relwidth=largura_entry)

        self.lb_aviao = Label(self.frame_1, text="Distância de viagem de avião (km):", bg='#dfe3ee', fg='#107db2')
        self.lb_aviao.place(relx=label_x, rely=altura_inicial + espacamento * 6)
        self.aviao_entry = Entry(self.frame_1, font=('verdana', 10))
        self.aviao_entry.place(relx=entry_x, rely=altura_inicial + espacamento * 6, relwidth=largura_entry)

        self.lb_carro = Label(self.frame_1, text="Distância de viagem de carro (km):", bg='#dfe3ee', fg='#107db2')
        self.lb_carro.place(relx=label_x, rely=altura_inicial + espacamento * 7)
        self.carro_entry = Entry(self.frame_1, font=('verdana', 10))
        self.carro_entry.place(relx=entry_x, rely=altura_inicial + espacamento * 7, relwidth=largura_entry)

        # Seleção do projeto (tipo de compensação)
        self.lb_project = Label(self.frame_1, text="Projeto de compensação:", bg='#dfe3ee', fg='#107db2')
        self.lb_project.place(relx=label_x, rely=altura_inicial + espacamento * 8)
        self.combo_project = ttk.Combobox(self.frame_1, font=('verdana', 10))
        self.combo_project['values'] = list(self.calculator.projects.keys())
        self.combo_project.place(relx=entry_x, rely=altura_inicial + espacamento * 8, relwidth=largura_entry)
        self.combo_project.set(list(self.calculator.projects.keys())[0])
        self.combo_project.bind("<<ComboboxSelected>>", self.update_project_fields)

        # Campos dinâmicos: tipo de árvore, energia renovável, manejo agrícola; aparecem conforme projeto
        self.lb_arvore_tipo = Label(self.frame_1, text="Tipo de árvore:", bg='#dfe3ee', fg='#107db2')
        self.combo_arvore_tipo = ttk.Combobox(self.frame_1, font=('verdana', 10), values=list(self.calculator.arvore_tipos.keys()))
        self.combo_arvore_tipo.set(list(self.calculator.arvore_tipos.keys())[0])

        self.lb_energia_renovavel = Label(self.frame_1, text="Tipo de energia renovável:", bg='#dfe3ee', fg='#107db2')
        self.combo_energia_renovavel = ttk.Combobox(self.frame_1, font=('verdana', 10), values=list(self.calculator.renovavel_factors.keys()))
        self.combo_energia_renovavel.set(list(self.calculator.renovavel_factors.keys())[0])

        self.lb_agricola_tipo = Label(self.frame_1, text="Tipo de manejo agrícola:", bg='#dfe3ee', fg='#107db2')
        self.combo_agricola_tipo = ttk.Combobox(self.frame_1, font=('verdana', 10), values=list(self.calculator.agricola_tipos.keys()))
        self.combo_agricola_tipo.set(list(self.calculator.agricola_tipos.keys())[0])

        # Botão para executar o cálculo, usando thread para não travar interface
        self.bt_calcular = Button(self.frame_1, text="Calcular", bd=2, bg='#107db2', fg='white', font=('verdana', 12, 'bold'), command=self.calcular_threaded)
        self.bt_calcular.place(relx=0.29, rely=0.89, relwidth=0.42, relheight=0.10)

        # Atualiza os campos extras e dinâmicos conforme seleção inicial
        self.update_profile_fields()
        self.update_project_fields()

    # Usa uma thread para rodar o cálculo sem travar a interface gráfica
    def calcular_threaded(self):
        threading.Thread(target=self.calcular).start()

    # Responsável por extrair dados da interface, chamar o cálculo, validar erros e mostrar na tabela
    def calcular(self):
        # Busca os dados dos campos conforme perfil, projeto e demais variáveis
        perfil = self.combo_perfil.get()
        data_calculo = self.data_entry.get()
        energia = safe_float(self.energia_entry.get())
        gasolina = safe_float(self.gasolina_entry.get())
        diesel = safe_float(self.diesel_entry.get())
        aviao = safe_float(self.aviao_entry.get())
        carro = safe_float(self.carro_entry.get())
        projeto = self.combo_project.get()
        extras = {}
        # Campos extra conforme perfil
        if perfil == "Cidade":
            extras['habitantes'] = safe_int(self.habitantes_entry.get())
        elif perfil == "Frota":
            extras['veiculos'] = safe_int(self.veiculos_entry.get())
        elif perfil == "Jurídica":
            extras['funcionarios'] = safe_int(self.funcionarios_entry.get())
        # Campos extra conforme projeto
        if projeto == "Energia Renovável":
            extras['energia_renovavel'] = self.combo_energia_renovavel.get()
        if projeto == "Reflorestamento":
            extras['tipo_arvore'] = self.combo_arvore_tipo.get()
        if projeto == "Manejo Agrícola Sustentável":
            extras['tipo_manejo'] = self.combo_agricola_tipo.get()

        # Chama o cálculo principal
        resultado = self.calculator.calcular(
            perfil, data_calculo, energia, gasolina, diesel, aviao, carro, projeto, extras
        )
        # Se deu erro, mostra mensagem e interrompe
        if 'erro' in resultado:
            messagebox.showerror("Erro", resultado['erro'])
            return
        # Limite de até 500 resultados na tabela
        if len(self.listaResults.get_children()) >= 500:
            messagebox.showwarning("Limite", "Remova resultados antigos antes de calcular novos.")
            return
        # Insere o resultado na tabela visual
        self.listaResults.insert(
            "", "end",
            values=(
                resultado['perfil'],
                resultado['info_adicional'],
                resultado['emissao_text'],
                f"{resultado['credits_needed']:.2f} créditos",
                f"${resultado['total_price']:.2f} USD",
                resultado['info_projeto'],
                resultado['data_calculo']
            )
        )
        # Atualiza rodapé com fatores usados para cálculo
        self.lb_fatores["text"] = "Fatores de emissão usados:\n" + resultado['fator_info']
        # Atualiza o label do campo energia conforme projeto
        self.lb_energia.config(text=resultado['unidade_energia_label'])

    # Mostra/esconde campos conforme perfil (PF, Frota, Jurídica, Cidade)
    def update_profile_fields(self, event=None):
        extra_y = 0.16 + 0.055 * 2
        perfil = self.combo_perfil.get()
        for entry in [self.habitantes_entry, self.veiculos_entry, self.funcionarios_entry]:
            entry.place_forget()
        if perfil == "Cidade":
            self.lb_extra['text'] = "Nº de habitantes:"
            self.habitantes_entry.place(relx=0.36, rely=extra_y, relwidth=0.56)
        elif perfil == "Frota":
            self.lb_extra['text'] = "Nº de veículos:"
            self.veiculos_entry.place(relx=0.36, rely=extra_y, relwidth=0.56)
        elif perfil == "Jurídica":
            self.lb_extra['text'] = "Nº de funcionários:"
            self.funcionarios_entry.place(relx=0.36, rely=extra_y, relwidth=0.56)
        else:
            self.lb_extra['text'] = ""

    # Mostra/esconde campos extras conforme projeto escolhido (Reflorestamento, Manejo e etc)
    def update_project_fields(self, event=None):
        altura_inicial = 0.16
        espacamento = 0.055
        selected_project = self.combo_project.get()
        # Ajusta texto do campo da energia entre kWh e hectares conforme projeto
        if selected_project == "Manejo Agrícola Sustentável":
            self.lb_energia.config(text="Área agrícola (hectares):")
        else:
            self.lb_energia.config(text="Consumo de energia elétrica (kWh):")
        # Esconde todos campos dinâmicos
        self.lb_arvore_tipo.place_forget()
        self.combo_arvore_tipo.place_forget()
        self.lb_energia_renovavel.place_forget()
        self.combo_energia_renovavel.place_forget()
        self.lb_agricola_tipo.place_forget()
        self.combo_agricola_tipo.place_forget()
        # Mostra campo específico conforme projeto selecionado
        if selected_project == "Reflorestamento":
            self.lb_arvore_tipo.place(relx=0.07, rely=altura_inicial + espacamento * 9)
            self.combo_arvore_tipo.place(relx=0.36, rely=altura_inicial + espacamento * 9, relwidth=0.56)
        elif selected_project == "Energia Renovável":
            self.lb_energia_renovavel.place(relx=0.07, rely=altura_inicial + espacamento * 9)
            self.combo_energia_renovavel.place(relx=0.36, rely=altura_inicial + espacamento * 9, relwidth=0.56)
        elif selected_project == "Manejo Agrícola Sustentável":
            self.lb_agricola_tipo.place(relx=0.07, rely=altura_inicial + espacamento * 9)
            self.combo_agricola_tipo.place(relx=0.36, rely=altura_inicial + espacamento * 9, relwidth=0.56)

    # Monta a tabela de resultados calculados
    def lista_frame2(self):
        self.listaResults = ttk.Treeview(
            self.frame_2, height=12,
            columns=("perfil", "info", "emissao", "creditos", "custo", "projeto", "data")
        )
        self.listaResults.heading("#0", text="", anchor='center')
        self.listaResults.heading("perfil", text="Perfil", anchor='center')
        self.listaResults.heading("info", text="Info Adicional", anchor='center')
        self.listaResults.heading("emissao", text="Emissão Total", anchor='center')
        self.listaResults.heading("creditos", text="Créditos Necessários", anchor='center')
        self.listaResults.heading("custo", text="Custo Projeto", anchor='center')
        self.listaResults.heading("projeto", text="Projeto Escolhido", anchor='center')
        self.listaResults.heading("data", text="Data do Cálculo", anchor='center')
        self.listaResults.column("#0", width=1, anchor='center')
        self.listaResults.column("perfil", width=120, anchor='center')
        self.listaResults.column("info", width=180, anchor='center')
        self.listaResults.column("emissao", width=220, anchor='center')
        self.listaResults.column("creditos", width=120, anchor='center')
        self.listaResults.column("custo", width=120, anchor='center')
        self.listaResults.column("projeto", width=180, anchor='center')
        self.listaResults.column("data", width=110, anchor='center')
        self.listaResults.place(relx=0.01, rely=0.13, relwidth=0.97, relheight=0.83)
        scrollbar = ttk.Scrollbar(self.frame_2, orient="vertical", command=self.listaResults.yview)
        self.listaResults.configure(yscroll=scrollbar.set)
        scrollbar.place(relx=0.98, rely=0.13, relwidth=0.02, relheight=0.83)

    # Remove todos resultados calculados e limpa todos campos
    def limpar_tudo(self):
        for item in self.listaResults.get_children():
            self.listaResults.delete(item)
        for e in [self.energia_entry, self.gasolina_entry, self.diesel_entry,
                  self.aviao_entry, self.carro_entry, self.habitantes_entry,
                  self.veiculos_entry, self.funcionarios_entry]:
            e.delete(0, END)
        # Reseta combos e data
        self.combo_perfil.set("Pessoa Física")
        self.combo_project.set(list(self.calculator.projects.keys())[0])
        self.combo_arvore_tipo.set(list(self.calculator.arvore_tipos.keys())[0])
        self.combo_energia_renovavel.set(list(self.calculator.renovavel_factors.keys())[0])
        self.combo_agricola_tipo.set(list(self.calculator.agricola_tipos.keys())[0])
        self.data_entry.delete(0, END)
        self.data_entry.insert(0, datetime.today().strftime('%d/%m/%Y'))

    # Monta o rodapé com informação dos fatores e aviso da regra internacional
    def rodape_info(self):
        self.lb_fatores = Label(
            self.root,
            text="Fatores e preços por fontes reais. Recomenda-se consulta à legislação e mercado antes de uso profissional.",
            bg='#1e3743', fg='#fff', font=('verdana', 9), justify='left'
        )
        self.lb_fatores.place(relx=0.02, rely=0.91)
        self.lb_footer = Label(
            self.root,
            text="1 crédito de carbono = 1 tonelada compensada de CO₂e.",
            bg='#1e3743', fg='#a2e6ad', font=('verdana', 9, 'italic')
        )
        self.lb_footer.place(relx=0.45, rely=0.96)

if __name__ == "__main__":
    Application()