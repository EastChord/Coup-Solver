"""
StrategyNode for Counterfactual Regret Minimization (CFR) Algorithm.

This module provides the StrategyNode class for managing information sets
in CFR training. Each node represents a single information set and tracks
strategy, regret, utility, and reach probabilities for that information set.
"""
import numpy as np
from typing import List, Any


class StrategyNode:
    """Strategy node for managing a single information set in CFR algorithm.
    
    This class represents a single information set in the game tree and manages
    strategy, regret, utility, and reach probabilities for that information set.
    It implements regret matching algorithm for strategy computation.
    
    Attributes:
        info (Any): Unique identifier for this information set
        actions (List): List of available actions at this information set
        num_actions (int): Number of available actions
        regret_sum (np.ndarray): Accumulated regrets for each action
        strategy (np.ndarray): Current strategy (probability distribution)
        strategy_sum (np.ndarray): Accumulated strategy for average computation
        my_reach (float): Current player's reach probability to this node
        opp_reach (float): Opponent's reach probability to this node
        util (float): Expected utility at this node
        action_utils (np.ndarray): Expected utility for each action (temporary storage)
    """
    
    def __init__(self, info: Any, actions: List) -> None:
        """Initialize strategy node for an information set.
        
        Args:
            info (Any): Unique identifier for this information set
            actions (List): List of available actions at this information set
            
        Raises:
            ValueError: If actions list is empty
        """
        if not actions:
            raise ValueError("Actions list cannot be empty")
            
        self.info = info
        self.actions = actions
        self.num_actions = len(actions)
        
        # Initialize arrays for regret and strategy tracking
        self.regret_sum = np.zeros(self.num_actions)
        self.strategy = np.zeros(self.num_actions)
        self.strategy_sum = np.zeros(self.num_actions)
        
        # Initialize reach probabilities (reset at start of each iteration)
        self.my_reach = 0.0
        self.opp_reach = 0.0
        
        # Initialize utility tracking
        self.util = 0.0
        self.action_utils = np.zeros(self.num_actions)
        
        # Initialize strategy to uniform distribution
        self.strategy = self.get_uniform_strategy()
    
    def normalize(self, array: np.ndarray) -> np.ndarray:
        """Normalize array using only positive values.
        
        Normalizes the input array so that the sum equals 1, using only
        positive values. If the sum of positive values is 0, returns
        a zero array instead.
        
        Args:
            array (np.ndarray): Array to normalize
            
        Returns:
            np.ndarray: Normalized array (sums to 1) or zero array if input sum is 0
        """
        # Use only positive values for regret matching
        positive_array = np.maximum(0, array)
        norm = positive_array.sum()
        return positive_array / norm if norm != 0 else np.zeros(len(positive_array))
    
    def get_uniform_strategy(self) -> np.ndarray:
        """Get uniform probability distribution over all actions.
        
        Returns:
            np.ndarray: Uniform strategy where each action has equal probability
        """
        return np.full(self.num_actions, 1.0 / self.num_actions)
    
    def get_strategy(self, my_reach_prob: float) -> np.ndarray:
        """Compute current strategy using regret matching.
        
        Implements regret matching algorithm:
        1. Normalize regret_sum to get current strategy
        2. If all regrets are non-positive, use uniform strategy (exploration)
        3. Update strategy_sum with weighted strategy
        4. Return computed strategy
        
        Args:
            my_reach_prob (float): Current player's reach probability to this node
            
        Returns:
            np.ndarray: Current strategy (probability distribution over actions)
        """
        # Step 1: Normalize regret_sum to get current strategy
        new_strategy = self.normalize(self.regret_sum)
        
        # Step 2: Use uniform strategy if all regrets are non-positive (exploration)
        if np.all(new_strategy == 0):
            new_strategy = self.get_uniform_strategy()
        
        # Update current strategy
        self.strategy = new_strategy
        
        # Step 3: Update strategy_sum with weighted strategy
        self.strategy_sum += my_reach_prob * self.strategy
        
        return self.strategy
    
    def get_average_strategy(self) -> np.ndarray:
        """Compute average strategy over all training iterations.
        
        The average strategy converges to Nash equilibrium as training progresses.
        This is the final strategy used for evaluation.
        
        Returns:
            np.ndarray: Average strategy (probability distribution over actions)
        """
        # Normalize strategy_sum to get average strategy
        strategy_sum_total = np.sum(self.strategy_sum)
        
        if strategy_sum_total > 0:
            return self.strategy_sum / strategy_sum_total
        else:
            # Fallback to uniform strategy if no strategy has been accumulated
            return self.get_uniform_strategy()
    
    def calculate_node_utility(self, action_utils: np.ndarray) -> float:
        """Calculate expected utility at this node.
        
        Computes the expected utility based on current strategy and
        utilities of child nodes for each action.
        
        Args:
            action_utils (np.ndarray): Expected utility for each action
            
        Returns:
            float: Expected utility at this node
        """
        # Store action utilities for regret calculation
        self.action_utils = action_utils.copy()
        
        # Calculate expected utility as dot product of strategy and action utilities
        self.util = np.dot(self.strategy, self.action_utils)
        
        return self.util
    
    def update_regrets(self, opp_reach_prob: float) -> None:
        """Update accumulated regrets based on counterfactual values.
        
        This method should be called after calculate_node_utility.
        Updates regret_sum for each action based on the difference between
        action utility and node utility, weighted by opponent's reach probability.
        
        Args:
            opp_reach_prob (float): Opponent's reach probability to this node
        """
        for a in range(self.num_actions):
            # Regret = action utility - node utility
            regret = self.action_utils[a] - self.util
            # Weight regret by opponent's reach probability
            self.regret_sum[a] += opp_reach_prob * regret
    
    def reset_reach_probabilities(self) -> None:
        """Reset reach probabilities to zero for next iteration.
        
        This method should be called at the start of each CFR iteration
        to reset the reach probabilities for both players.
        """
        self.my_reach = 0.0
        self.opp_reach = 0.0
    
    def initialize_reach_probabilities(self, my_reach: float = 1.0, opp_reach: float = 1.0) -> None:
        """Set initial reach probabilities for root node.
        
        Args:
            my_reach (float): Initial reach probability for current player. Defaults to 1.0
            opp_reach (float): Initial reach probability for opponent. Defaults to 1.0
        """
        self.my_reach = my_reach
        self.opp_reach = opp_reach
    
    def reset_strategy_sum(self) -> None:
        """Reset accumulated strategy sum to zero.
        
        This method is used for FSI-CFR to reset the accumulated
        strategy sum when needed.
        """
        self.strategy_sum.fill(0.0)
    
    def __repr__(self) -> str:
        """String representation of the strategy node.
        
        Returns:
            str: String representation showing info and current strategy
        """
        return f"StrategyNode(info={self.info}, actions={self.actions}, strategy={self.strategy})"
    
    def __str__(self) -> str:
        """Human-readable string representation.
        
        Returns:
            str: Human-readable representation of the strategy node
        """
        return f"StrategyNode(info={self.info}, num_actions={self.num_actions}, util={self.util:.3f})"
