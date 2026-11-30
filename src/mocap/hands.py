"""Manos de 21 puntos: asociación anatómica, filtrado y contrato UDP opcional."""
import itertools
import math

FINGERS = {'thumb': (1, 2, 3, 4), 'index': (5, 6, 7, 8),
           'middle': (9, 10, 11, 12), 'ring': (13, 14, 15, 16),
           'pinky': (17, 18, 19, 20)}
CONNECTIONS = tuple((a, b) for chain in FINGERS.values() for a, b in zip((0, *chain), chain)) + ((5, 9), (9, 13), (13, 17))


def associate(result, pose_image):
    """Asignación única por muñeca 2D; no depende del espejo de la ventana."""
    if len(pose_image) != 33:
        return {}, {}
    candidates = []
    for i, hand in enumerate(result.hand_landmarks):
        if len(hand) != 21 or len(result.hand_world_landmarks[i]) != 21:
            continue
        wrist = hand[0]
        if not (0 <= wrist.x <= 1 and 0 <= wrist.y <= 1):
            continue
        for side, index in (('L', 15), ('R', 16)):
            p = pose_image[index]
            if (p.visibility or 0) < .3:
                continue
            distance = math.hypot(wrist.x-p.x, wrist.y-p.y)
            if distance < .16:
                candidates.append((distance, i, side))
    # Como máximo dos manos. Maximizar correspondencias y minimizar distancia;
    # no asignar dos detecciones al mismo brazo ni intercambiar manos cruzadas.
    assignments = [()]
    for size in (1, 2):
        assignments.extend(c for c in itertools.combinations(candidates, size)
                           if len({v[1] for v in c}) == size and len({v[2] for v in c}) == size)
    chosen = min(assignments, key=lambda c: (-len(c), sum(v[0] for v in c)))
    hands, image = {}, {}
    for distance, i, side in chosen:
        world = result.hand_world_landmarks[i]
        score = result.handedness[i][0].score if result.handedness[i] else 0.
        hands[side] = dict(handedness_score=float(score),
                           landmarks=[dict(x=p.x, y=p.y, z=p.z) for p in world])
        image[side] = result.hand_landmarks[i]
    return hands, image


class HandFilter:
    def __init__(self):
        from mocap.core import OneEuro
        self.filters = {side: [[OneEuro(2., 2.) for _ in range(3)] for _ in range(21)] for side in ('L', 'R')}

    def apply(self, hands, t):
        return {side: dict(handedness_score=hand['handedness_score'],
                           landmarks=[{k: f(point[k], t) for k, f in zip(('x', 'y', 'z'), filters)}
                                      for point, filters in zip(hand['landmarks'], self.filters[side])])
                for side, hand in hands.items()}


def validate_hands(hands):
    from mocap.core import finite
    if not isinstance(hands, dict) or not set(hands) <= {'L', 'R'}:
        raise ValueError('Manos inválidas')
    for hand in hands.values():
        if not isinstance(hand, dict) or not finite(hand.get('handedness_score')) or not 0 <= hand['handedness_score'] <= 1:
            raise ValueError('Clasificación de mano inválida')
        points = hand.get('landmarks')
        if not isinstance(points, list) or len(points) != 21:
            raise ValueError('Se requieren 21 puntos por mano')
        for p in points:
            if not isinstance(p, dict) or not all(finite(p.get(k)) and abs(p[k]) <= 2 for k in ('x', 'y', 'z')):
                raise ValueError('Punto de mano inválido')


def draw(cv2, frame, hands, mirror=False):
    h, w = frame.shape[:2]
    for side, landmarks in hands.items():
        points = {i: (int((1-p.x if mirror else p.x)*w), int(p.y*h))
                  for i, p in enumerate(landmarks) if 0 <= p.x < 1 and 0 <= p.y < 1}
        color = (80, 255, 100) if side == 'L' else (255, 180, 70)
        for a, b in CONNECTIONS:
            if a in points and b in points:
                cv2.line(frame, points[a], points[b], color, 2, cv2.LINE_AA)
        for p in points.values():
            cv2.circle(frame, p, 3, (245, 245, 245), -1, cv2.LINE_AA)
