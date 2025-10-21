import random
import copy
from typing import List, Tuple, Optional, Dict, Any

class CoupGame:
    def __init__(self, seed=None):
        """
        게임 초기화:
        - 2명의 플레이어 객체 생성 (각각 코인 2개, 카드 1장 소유)
        - 궁정 덱 (13장) 초기화
        - 현재 플레이어(current_player) 설정
        - 게임 상태(game_phase) 설정 (예: 'action', 'response_challenge', 'response_block')
        - random 모듈 시드 설정
        """
        if seed is not None:
            random.seed(seed)
        
        # 카드 타입 정의
        self.CARD_TYPES = ['duke', 'assassin', 'captain', 'ambassador', 'contessa']
        self.CARD_COUNTS = [3, 3, 3, 3, 3]  # 각 카드 타입별 개수
        
        # 전체 덱 생성 (15장)
        self.full_deck = []
        for card_type, count in zip(self.CARD_TYPES, self.CARD_COUNTS):
            self.full_deck.extend([card_type] * count)
        
        # 게임 초기화
        self.reset_game()
    
    def reset_game(self):
        """게임을 초기 상태로 리셋"""
        # 덱 섞기
        self.court_deck = self.full_deck.copy()
        random.shuffle(self.court_deck)
        
        # 플레이어 초기화
        self.players = [
            {'coins': 2, 'cards': [], 'influence': 1},
            {'coins': 2, 'cards': [], 'influence': 1}
        ]
        
        # 각 플레이어에게 카드 1장씩 나눠주기
        for i in range(2):
            self.players[i]['cards'] = [self.court_deck.pop()]
        
        # 게임 상태 초기화
        self.current_player = random.randint(0, 1)
        self.game_phase = 'action'  # 'action', 'response_challenge', 'response_block', 'challenge_result'
        self.last_action = None
        self.last_action_player = None
        self.challenge_target = None
        self.block_target = None
        self.game_over = False
        self.winner = None

    def get_current_player(self):
        """
        현재 결정을 내려야 하는 플레이어의 인덱스(0 또는 1)를 반환합니다.
        """
        return self.current_player

    def get_game_state(self):
        """
        현재 게임의 '정보 집합(Information Set)'을 생성하기 위한 전체 상태를 반환합니다.
        CFR 알고리즘이 노드를 식별할 수 있도록 해시 가능한(hashable) 형태로 반환하는 것이 좋습니다.
        
        포함되어야 할 정보:
        - 현재 플레이어
        - 각 플레이어의 코인 수
        - 각 플레이어의 실제 카드 (알고리즘 학습을 위해 클래스는 진실을 알아야 함)
        - 덱에 남은 카드 수 (또는 카드 구성)
        - 현재 게임 단계 (예: 'P0_ACTION', 'P1_RESPONSE_TO_ASSASSINATE', 'P0_CHALLENGE_BLOCK')
        - (선택적) 마지막으로 수행된 행동
        """
        # 각 플레이어의 카드 정보 (실제 카드 타입들)
        player_cards = []
        for player in self.players:
            player_cards.append(tuple(sorted(player['cards'])))
        
        # 덱에 남은 카드들의 타입별 개수
        deck_counts = {}
        for card_type in self.CARD_TYPES:
            deck_counts[card_type] = self.court_deck.count(card_type)
        
        # 게임 상태를 해시 가능한 튜플로 반환
        state = (
            self.current_player,
            tuple(player['coins'] for player in self.players),
            tuple(player_cards),
            tuple(deck_counts[card_type] for card_type in self.CARD_TYPES),
            self.game_phase,
            self.last_action,
            self.last_action_player,
            self.challenge_target,
            self.block_target,
            self.game_over
        )
        
        return state

    def get_legal_actions(self):
        """
        현재 게임 상태와 현재 플레이어를 기준으로 가능한 모든 행동의 리스트를 반환합니다.
        
        예시:
        - 턴 시작 시: ['income', 'foreign_aid', 'tax', 'assassinate', 'steal', 'exchange']
          (단, 코인이 3개 미만이면 'assassinate' 제외, 7개 이상이면 ['coup']만 반환)
        - 상대가 'tax' 선언 시: ['allow_tax', 'challenge_tax']
        - 상대가 'foreign_aid' 선언 시: ['allow_fa', 'block_fa_duke']
        - 상대가 'block_fa_duke' 선언 시: ['allow_block', 'challenge_block']
        """
        if self.game_over:
            return []
        
        current_coins = self.players[self.current_player]['coins']
        actions = []
        
        if self.game_phase == 'action':
            # 코인 7개 이상이면 반드시 쿠
            if current_coins >= 7:
                actions = ['coup']
            else:
                # 기본 행동들
                actions = ['income', 'foreign_aid']
                
                # 캐릭터 행동들
                if current_coins >= 3:  # 암살 비용
                    actions.append('assassinate')
                actions.extend(['tax', 'steal', 'exchange'])
        
        elif self.game_phase == 'response_challenge':
            # 상대방의 행동에 대한 대응
            if self.last_action == 'tax':
                actions = ['allow_tax', 'challenge_tax']
            elif self.last_action == 'assassinate':
                actions = ['allow_assassinate', 'challenge_assassinate', 'block_assassinate_contessa']
            elif self.last_action == 'steal':
                actions = ['allow_steal', 'challenge_steal', 'block_steal_captain', 'block_steal_ambassador']
            elif self.last_action == 'exchange':
                actions = ['allow_exchange', 'challenge_exchange']
            elif self.last_action == 'foreign_aid':
                actions = ['allow_fa', 'block_fa_duke']
        
        elif self.game_phase == 'response_block':
            # 블록에 대한 대응
            if self.block_target == 'fa_duke':
                actions = ['allow_block', 'challenge_block']
            elif self.block_target == 'assassinate_contessa':
                actions = ['allow_block', 'challenge_block']
            elif self.block_target in ['steal_captain', 'steal_ambassador']:
                actions = ['allow_block', 'challenge_block']
        
        return actions

    def apply_action(self, action):
        """
        선택된 행동을 게임 상태에 적용합니다.
        이 메서드는 행동을 처리하고, 필요시 턴이나 게임 단계를 변경합니다.
        
        - 예: 'income' 적용 -> P0 코인 +1, 턴을 P1로 넘김, 상태를 'action'으로 설정.
        - 예: 'tax' 적용 -> 게임 단계를 'response_challenge'로 변경, 턴을 P1로 넘김.
        - 예: 'challenge_tax' 적용 -> P0의 카드를 확인하고, 결과에 따라 게임 종료 상태로 변경.
        - 예: 'allow_tax' 적용 -> P0 코인 +3, 턴을 P1로 넘김, 상태를 'action'으로 설정.
        """
        if self.game_over:
            return
        
        current_player = self.current_player
        other_player = 1 - current_player
        
        if self.game_phase == 'action':
            self._handle_action_phase(action, current_player, other_player)
        elif self.game_phase == 'response_challenge':
            self._handle_response_challenge_phase(action, current_player, other_player)
        elif self.game_phase == 'response_block':
            self._handle_response_block_phase(action, current_player, other_player)
    
    def _handle_action_phase(self, action, current_player, other_player):
        """액션 단계 처리"""
        if action == 'income':
            self.players[current_player]['coins'] += 1
            self._next_turn()
        
        elif action == 'foreign_aid':
            self.last_action = 'foreign_aid'
            self.last_action_player = current_player
            self.game_phase = 'response_challenge'
            self.current_player = other_player
        
        elif action == 'coup':
            self.players[current_player]['coins'] -= 7
            self._eliminate_player(other_player)
        
        elif action == 'tax':
            self.last_action = 'tax'
            self.last_action_player = current_player
            self.game_phase = 'response_challenge'
            self.current_player = other_player
        
        elif action == 'assassinate':
            self.players[current_player]['coins'] -= 3
            self.last_action = 'assassinate'
            self.last_action_player = current_player
            self.game_phase = 'response_challenge'
            self.current_player = other_player
        
        elif action == 'steal':
            self.last_action = 'steal'
            self.last_action_player = current_player
            self.game_phase = 'response_challenge'
            self.current_player = other_player
        
        elif action == 'exchange':
            self.last_action = 'exchange'
            self.last_action_player = current_player
            self.game_phase = 'response_challenge'
            self.current_player = other_player
    
    def _handle_response_challenge_phase(self, action, current_player, other_player):
        """도전/대응 단계 처리"""
        if action.startswith('allow_'):
            # 허용 - 원래 행동 실행
            self._execute_original_action()
        
        elif action.startswith('challenge_'):
            # 도전 - 카드 확인
            self._handle_challenge(other_player, current_player)
        
        elif action.startswith('block_'):
            # 블록 시도
            self._handle_block_attempt(action, current_player, other_player)
    
    def _handle_response_block_phase(self, action, current_player, other_player):
        """블록에 대한 대응 처리"""
        if action == 'allow_block':
            # 블록 허용 - 원래 행동 실패
            self._next_turn()
        
        elif action == 'challenge_block':
            # 블록 도전 - 블록한 플레이어의 카드 확인
            self._handle_challenge(current_player, other_player)
    
    def _execute_original_action(self):
        """원래 선언된 행동을 실행"""
        action_player = self.last_action_player
        
        if self.last_action == 'foreign_aid':
            self.players[action_player]['coins'] += 2
        
        elif self.last_action == 'tax':
            self.players[action_player]['coins'] += 3
        
        elif self.last_action == 'assassinate':
            self._eliminate_player(1 - action_player)
        
        elif self.last_action == 'steal':
            target_player = 1 - action_player
            stolen_coins = min(2, self.players[target_player]['coins'])
            self.players[target_player]['coins'] -= stolen_coins
            self.players[action_player]['coins'] += stolen_coins
        
        elif self.last_action == 'exchange':
            self._handle_exchange(action_player)
        
        self._next_turn()
    
    def _handle_exchange(self, player):
        """교환 행동 처리"""
        # 덱에서 2장 뽑기
        drawn_cards = []
        for _ in range(2):
            if self.court_deck:
                drawn_cards.append(self.court_deck.pop())
        
        # 플레이어의 현재 카드와 새로 뽑은 카드 중에서 1장 선택
        # (CFR 알고리즘을 위해 랜덤하게 선택)
        all_cards = self.players[player]['cards'] + drawn_cards
        chosen_card = random.choice(all_cards)
        
        # 선택된 카드를 플레이어에게 주고 나머지는 덱에 돌려놓기
        self.players[player]['cards'] = [chosen_card]
        remaining_cards = [card for card in all_cards if card != chosen_card]
        self.court_deck.extend(remaining_cards)
        random.shuffle(self.court_deck)
    
    def _handle_challenge(self, challenged_player, challenger):
        """도전 처리"""
        action = self.last_action
        action_player = self.last_action_player
        
        # 도전받은 플레이어가 해당 카드를 가지고 있는지 확인
        has_card = self._check_card_ownership(challenged_player, action)
        
        if has_card:
            # 도전 실패 - 도전한 플레이어가 영향력 잃음
            self._eliminate_player(challenger)
            # 원래 행동 실행
            self._execute_original_action()
        else:
            # 도전 성공 - 도전받은 플레이어가 영향력 잃음
            self._eliminate_player(challenged_player)
            # 원래 행동 실패 (비용 환불)
            if action == 'assassinate':
                self.players[action_player]['coins'] += 3
            self._next_turn()
    
    def _handle_block_attempt(self, action, blocking_player, action_player):
        """블록 시도 처리"""
        self.block_target = action.replace('block_', '')
        self.game_phase = 'response_block'
        self.current_player = action_player
    
    def _check_card_ownership(self, player, action):
        """플레이어가 해당 행동에 필요한 카드를 가지고 있는지 확인"""
        player_cards = self.players[player]['cards']
        
        if action == 'tax':
            return 'duke' in player_cards
        elif action == 'assassinate':
            return 'assassin' in player_cards
        elif action == 'steal':
            return 'captain' in player_cards
        elif action == 'exchange':
            return 'ambassador' in player_cards
        elif self.block_target == 'fa_duke':
            return 'duke' in player_cards
        elif self.block_target == 'assassinate_contessa':
            return 'contessa' in player_cards
        elif self.block_target in ['steal_captain', 'steal_ambassador']:
            return self.block_target.split('_')[1] in player_cards
        
        return False
    
    def _eliminate_player(self, player):
        """플레이어 제거 (게임 종료)"""
        self.players[player]['influence'] = 0
        self.game_over = True
        self.winner = 1 - player
    
    def _next_turn(self):
        """다음 턴으로 넘기기"""
        self.current_player = 1 - self.current_player
        self.game_phase = 'action'
        self.last_action = None
        self.last_action_player = None
        self.challenge_target = None
        self.block_target = None

    def is_terminal(self):
        """
        게임이 종료되었는지 여부 (True/False)를 반환합니다.
        (한 플레이어가 영향력을 잃었을 때 True)
        """
        return self.game_over

    def get_payoff(self):
        """
        게임이 종료되었을 때, 승리/패배 값을 반환합니다.
        예: 플레이어 0이 이기면 (1, -1), 플레이어 1이 이기면 (-1, 1)
        게임이 진행 중이면 (0, 0)을 반환합니다.
        """
        if not self.game_over:
            return (0, 0)
        
        if self.winner == 0:
            return (1, -1)
        elif self.winner == 1:
            return (-1, 1)
        else:
            return (0, 0)

    def clone(self):
        """
        현재 게임 상태의 완전한 깊은 복사(deep copy) 객체를 반환합니다.
        (CFR 트리 탐색에 필수적)
        """
        # 새로운 게임 객체 생성 (시드 없이)
        cloned_game = CoupGame()
        
        # 모든 상태를 깊은 복사
        cloned_game.players = copy.deepcopy(self.players)
        cloned_game.court_deck = self.court_deck.copy()
        cloned_game.current_player = self.current_player
        cloned_game.game_phase = self.game_phase
        cloned_game.last_action = self.last_action
        cloned_game.last_action_player = self.last_action_player
        cloned_game.challenge_target = self.challenge_target
        cloned_game.block_target = self.block_target
        cloned_game.game_over = self.game_over
        cloned_game.winner = self.winner
        
        # full_deck도 복사 (원본과 동일하게 유지)
        cloned_game.full_deck = self.full_deck.copy()
        
        return cloned_game