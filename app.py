import streamlit as st
import json, time, random
from pathlib import Path
from datetime import datetime
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.units import cm

st.set_page_config(page_title='Gusanito Saber Pro - Biofísica', page_icon='🐍', layout='wide')
QUESTIONS_PATH = Path(__file__).parent / 'questions.json'

def load_questions():
    with open(QUESTIONS_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)['questions']

def init_state():
    defaults = dict(started=False, finished=False, current_q=0, score=0, answers=[], question_start=None,
                    snake=[(5,5),(4,5),(3,5)], direction='RIGHT', pending_direction='RIGHT', food={},
                    last_move=time.time(), last_input=time.time(), alive=True, round_locked=False,
                    questions_order=[], student_name='', config_time=90, config_grid=16, config_speed=0.23,
                    config_inactivity=7)
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

def reset_game():
    for k in list(st.session_state.keys()): del st.session_state[k]
    init_state()

def place_food():
    grid = st.session_state.config_grid
    snake = set(st.session_state.snake)
    zones = {
        'A': (range(1, grid//2), range(1, grid//2)),
        'B': (range(grid//2, grid-1), range(1, grid//2)),
        'C': (range(1, grid//2), range(grid//2, grid-1)),
        'D': (range(grid//2, grid-1), range(grid//2, grid-1)),
    }
    used = set(snake); positions = {}
    for label in ['A','B','C','D']:
        xs, ys = list(zones[label][0]), list(zones[label][1])
        while True:
            p = (random.choice(xs), random.choice(ys))
            if p not in used:
                positions[label] = p; used.add(p); break
    st.session_state.food = positions

def start_round():
    grid = st.session_state.config_grid
    st.session_state.snake = [(grid//2, grid//2), (grid//2-1, grid//2), (grid//2-2, grid//2)]
    st.session_state.direction = st.session_state.pending_direction = 'RIGHT'
    st.session_state.alive = True; st.session_state.round_locked = False
    st.session_state.question_start = time.time(); st.session_state.last_move = time.time(); st.session_state.last_input = time.time()
    place_food()

def start_exam(questions, n):
    st.session_state.started = True; st.session_state.finished = False; st.session_state.current_q = 0
    st.session_state.score = 0; st.session_state.answers = []
    st.session_state.questions_order = random.sample(range(len(questions)), k=min(n, len(questions)))
    start_round()

def current_question(questions):
    return questions[st.session_state.questions_order[st.session_state.current_q]]

def update_direction(key):
    opposite = {'UP':'DOWN','DOWN':'UP','LEFT':'RIGHT','RIGHT':'LEFT'}
    if key != opposite.get(st.session_state.direction):
        st.session_state.pending_direction = key; st.session_state.last_input = time.time()

def move_snake():
    if st.session_state.round_locked: return None
    now = time.time()
    if now - st.session_state.last_move < st.session_state.config_speed: return None
    st.session_state.direction = st.session_state.pending_direction; st.session_state.last_move = now
    x, y = st.session_state.snake[0]
    new = {'UP':(x,y-1),'DOWN':(x,y+1),'LEFT':(x-1,y),'RIGHT':(x+1,y)}[st.session_state.direction]
    grid = st.session_state.config_grid
    if new[0] < 0 or new[0] >= grid or new[1] < 0 or new[1] >= grid or new in st.session_state.snake:
        return ('lost', 'Choque con pared o consigo mismo.')
    st.session_state.snake.insert(0, new)
    for label, pos in st.session_state.food.items():
        if new == pos: return ('answer', label)
    st.session_state.snake.pop(); return None

def register_answer(q, chosen, reason):
    correct = q['correct']; ok = chosen == correct
    points = q.get('points',1) if ok else 0
    st.session_state.score += points
    st.session_state.answers.append(dict(number=st.session_state.current_q+1, topic=q.get('topic',''), question=q['stem'],
        statements=q.get('statements',[]), options=q['options'], chosen=chosen or 'Sin respuesta', correct=correct,
        is_correct=ok, points=points, max_points=q.get('points',1), reason=reason, feedback=q.get('feedback','')))
    st.session_state.round_locked = True

def next_question_or_finish():
    if st.session_state.current_q + 1 >= len(st.session_state.questions_order):
        st.session_state.finished = True; st.session_state.started = False
    else:
        st.session_state.current_q += 1; start_round()

def render_grid():
    grid = st.session_state.config_grid; snake = set(st.session_state.snake); head = st.session_state.snake[0]
    food = {v:k for k,v in st.session_state.food.items()}
    html = f'''<style>.board{{display:grid;grid-template-columns:repeat({grid},28px);gap:2px;background:#1b1f24;padding:10px;border-radius:16px;width:fit-content}}.cell{{width:28px;height:28px;border-radius:7px;background:#f4f6f8;display:flex;align-items:center;justify-content:center;font-weight:800}}.head{{background:#2e7d32;color:white}}.body{{background:#81c784}}.food{{background:#ffcc80;border:2px solid #ef6c00;color:#111}}</style><div class="board">'''
    for y in range(grid):
        for x in range(grid):
            p = (x,y); cls='cell'; lab=''
            if p == head: cls += ' head'; lab='●'
            elif p in snake: cls += ' body'
            elif p in food: cls += ' food'; lab=food[p]
            html += f'<div class="{cls}">{lab}</div>'
    return html + '</div>'

def grade(score, max_score):
    return round((score/max_score)*5, 2) if max_score else 0

def make_pdf(name, answers, score, max_score):
    buf = BytesIO(); doc = SimpleDocTemplate(buf, pagesize=letter, rightMargin=2*cm, leftMargin=2*cm, topMargin=1.5*cm, bottomMargin=1.5*cm)
    styles = getSampleStyleSheet(); styles.add(ParagraphStyle(name='SmallX', parent=styles['BodyText'], fontSize=8.5, leading=11))
    story = [Paragraph('Informe de resultados - Gusanito Saber Pro de Biofísica Básica', styles['Title']),
             Paragraph(f'<b>Estudiante:</b> {name or "Sin nombre"}', styles['BodyText']),
             Paragraph(f'<b>Fecha:</b> {datetime.now().strftime("%Y-%m-%d %H:%M")}', styles['BodyText']),
             Paragraph(f'<b>Puntaje:</b> {score}/{max_score} | <b>Nota:</b> {grade(score,max_score)}/5.0', styles['BodyText']), Spacer(1,12)]
    data=[['Pregunta','Tema','Marcada','Correcta','Puntos']]+[[str(a['number']),a['topic'],a['chosen'],a['correct'],f"{a['points']}/{a['max_points']}"] for a in answers]
    tbl=Table(data, colWidths=[1.6*cm,5.2*cm,2.5*cm,2.5*cm,2.2*cm]); tbl.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('GRID',(0,0),(-1,-1),.4,colors.grey),('FONTSIZE',(0,0),(-1,-1),8)]))
    story += [tbl, Spacer(1,14), Paragraph('Retroalimentación por pregunta', styles['Heading2'])]
    for a in answers:
        story += [Paragraph(f"<b>Pregunta {a['number']} - {a['topic']}</b>", styles['Heading3']), Paragraph(f"<b>Enunciado:</b> {a['question']}", styles['SmallX'])]
        if a['statements']: story.append(Paragraph('<br/>'.join([f'{i+1}. {s}' for i,s in enumerate(a['statements'])]), styles['SmallX']))
        story += [Paragraph('<br/>'.join([f'{k}. {v}' for k,v in a['options'].items()]), styles['SmallX']), Paragraph(f"<b>Marcada:</b> {a['chosen']} | <b>Correcta:</b> {a['correct']}", styles['SmallX']), Paragraph(f"<b>Motivo:</b> {a['reason']}", styles['SmallX']), Paragraph(f"<b>Retroalimentación:</b> {a['feedback']}", styles['SmallX']), Spacer(1,10)]
    doc.build(story); buf.seek(0); return buf

init_state(); questions = load_questions()
st.title('🐍 Gusanito Saber Pro: Biofísica Básica')
st.caption('Preguntas tipo Saber Pro con temporizador, selección motora y reporte PDF.')
with st.sidebar:
    st.header('Configuración')
    st.session_state.student_name = st.text_input('Nombre del estudiante', st.session_state.student_name)
    n_questions = st.slider('Número de preguntas', 5, len(questions), min(10,len(questions)))
    st.session_state.config_time = st.selectbox('Tiempo por pregunta', [60,90], index=1, format_func=lambda x: f'{x} segundos')
    st.session_state.config_grid = st.slider('Tamaño del mapa', 12, 22, 16)
    speed = st.selectbox('Velocidad', ['Lenta','Media','Rápida'], index=1)
    st.session_state.config_speed = {'Lenta':.32,'Media':.23,'Rápida':.16}[speed]
    st.session_state.config_inactivity = st.slider('Máximo sin mover', 4, 12, 7)
    if st.button('Reiniciar'): reset_game(); st.rerun()

st.info('Usa los botones para mover el gusanito y comer la opción correcta. Si choca, se queda quieto, se acaba el tiempo o come una opción incorrecta, esa pregunta vale 0.')

if not st.session_state.started and not st.session_state.finished:
    if st.button('▶️ Iniciar juego', type='primary'):
        start_exam(questions, n_questions); st.rerun()
elif st.session_state.started:
    q = current_question(questions); elapsed=int(time.time()-st.session_state.question_start); remaining=max(0, st.session_state.config_time-elapsed)
    max_score=sum(questions[i].get('points',1) for i in st.session_state.questions_order)
    c1,c2,c3=st.columns(3); c1.metric('Pregunta', f"{st.session_state.current_q+1}/{len(st.session_state.questions_order)}"); c2.metric('Tiempo', f'{remaining}s'); c3.metric('Puntaje', f'{st.session_state.score}/{max_score}')
    st.progress(remaining/st.session_state.config_time)
    if time.time()-st.session_state.last_input > st.session_state.config_inactivity and not st.session_state.round_locked:
        register_answer(q, None, 'Pregunta perdida por inactividad.'); st.rerun()
    if remaining <= 0 and not st.session_state.round_locked:
        register_answer(q, None, 'Tiempo agotado.'); st.rerun()
    left,right=st.columns([1.05,1])
    with left:
        st.subheader(q['topic']); st.markdown(f"**{q['stem']}**")
        for i,s in enumerate(q.get('statements',[]),1): st.markdown(f'{i}. {s}')
        st.markdown('### Opciones')
        for k,v in q['options'].items(): st.markdown(f'**{k}.** {v}')
        b1,b2,b3=st.columns(3)
        with b2:
            if st.button('⬆️', use_container_width=True): update_direction('UP')
        b1,b2,b3=st.columns(3)
        with b1:
            if st.button('⬅️', use_container_width=True): update_direction('LEFT')
        with b2:
            if st.button('⬇️', use_container_width=True): update_direction('DOWN')
        with b3:
            if st.button('➡️', use_container_width=True): update_direction('RIGHT')
    with right:
        event=move_snake()
        if event and not st.session_state.round_locked:
            if event[0]=='lost': register_answer(q, None, event[1])
            elif event[0]=='answer': register_answer(q, event[1], 'El gusanito comió una opción.')
            st.rerun()
        st.markdown(render_grid(), unsafe_allow_html=True)
    if st.session_state.round_locked:
        last=st.session_state.answers[-1]
        st.success('Correcta.' if last['is_correct'] else 'Pregunta perdida: 0 puntos.')
        st.write(last['feedback'])
        if st.button('Siguiente pregunta', type='primary'): next_question_or_finish(); st.rerun()
    else:
        time.sleep(.08); st.rerun()
elif st.session_state.finished:
    max_score=sum(a['max_points'] for a in st.session_state.answers)
    st.success('Juego finalizado.')
    st.metric('Nota final', f'{grade(st.session_state.score,max_score)}/5.0')
    st.dataframe([{ 'Pregunta':a['number'], 'Tema':a['topic'], 'Marcada':a['chosen'], 'Correcta':a['correct'], 'Puntos':f"{a['points']}/{a['max_points']}" } for a in st.session_state.answers], use_container_width=True)
    for a in st.session_state.answers:
        with st.expander(f"Pregunta {a['number']} - {a['topic']}"):
            st.write(a['feedback'])
    pdf=make_pdf(st.session_state.student_name, st.session_state.answers, st.session_state.score, max_score)
    st.download_button('📄 Descargar informe PDF', data=pdf, file_name='informe_gusanito_biofisica.pdf', mime='application/pdf', type='primary')
    if st.button('Jugar de nuevo'): reset_game(); st.rerun()
