"""
因子公式解析器
基于Python AST解析公式表达式，支持Alpha101风格的因子定义

支持的语法：
- 基础数据字段：open, high, low, close, volume, amount, turnover, pct_change
- 横截面算子：rank, zscore, quantile
- 时序算子：delay, delta, ts_mean, ts_std, ts_min, ts_max, ts_rank, ts_sum, ts_corr, ts_cov, decay_linear
- 数学函数：abs, log, sign, max, min, pow
- 条件算子：if_else
- 运算符：+, -, *, /, >, <, ==, !=, &, |

示例：
    rank(1/pe) * 0.6 + rank(delta(close, 20) / delay(close, 20)) * 0.4
"""
import ast
from typing import Dict, List, Set, Any
import pandas as pd
import numpy as np

from app.utils.operators import OPERATORS


# 基础数据字段
BASE_FIELDS = {
    'open', 'high', 'low', 'close', 'volume', 'amount',
    'turnover', 'pct_change', 'pe', 'pb', 'ps', 'roe',
    'roa', 'market_cap', 'float_cap'
}


class FormulaParser:
    """因子公式解析器"""

    def __init__(self):
        self.variables: Set[str] = set()
        self.operators: Set[str] = set()

    def validate(self, formula: str) -> Dict[str, List[str]]:
        """
        验证公式语法（不执行）

        Args:
            formula: 因子公式表达式

        Returns:
            {"variables": [...], "operators": [...]}

        Raises:
            SyntaxError: 公式语法错误
            NameError: 使用了未定义的变量或算子
        """
        self.variables = set()
        self.operators = set()

        try:
            tree = ast.parse(formula, mode='eval')
        except SyntaxError as e:
            raise SyntaxError(f"公式语法错误: {str(e)}")

        # 遍历AST检查所有引用
        self._check_node(tree.body)

        return {
            "variables": sorted(list(self.variables)),
            "operators": sorted(list(self.operators))
        }

    def evaluate(self, formula: str, data: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """
        执行因子公式计算

        Args:
            formula: 因子公式表达式
            data: 数据字典 {'close': DataFrame, 'open': DataFrame, ...}
                  每个DataFrame的index为日期，columns为股票代码

        Returns:
            因子值DataFrame (index=日期, columns=股票代码)
        """
        # 验证公式
        self.validate(formula)

        # 检查所需数据字段是否都存在
        missing_fields = self.variables - set(data.keys())
        if missing_fields:
            raise ValueError(f"缺少数据字段: {missing_fields}")

        # 解析并执行
        tree = ast.parse(formula, mode='eval')
        result = self._eval_node(tree.body, data)

        # 确保结果是DataFrame
        if isinstance(result, (int, float)):
            # 标量结果，扩展为与输入相同shape的DataFrame
            template = list(data.values())[0]
            result = pd.DataFrame(result, index=template.index, columns=template.columns)

        return result

    def _check_node(self, node: ast.AST):
        """检查AST节点"""
        if isinstance(node, ast.Name):
            name = node.id
            if name in BASE_FIELDS:
                self.variables.add(name)
            elif name in OPERATORS:
                self.operators.add(name)
            elif name not in ('True', 'False', 'None'):
                raise NameError(f"未定义的名称: {name}")

        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
                if func_name in OPERATORS:
                    self.operators.add(func_name)
                else:
                    raise NameError(f"未定义的算子: {func_name}")
            for arg in node.args:
                self._check_node(arg)

        elif isinstance(node, ast.BinOp):
            self._check_node(node.left)
            self._check_node(node.right)
            if isinstance(node.op, ast.Add):
                self.operators.add('+')
            elif isinstance(node.op, ast.Sub):
                self.operators.add('-')
            elif isinstance(node.op, ast.Mult):
                self.operators.add('*')
            elif isinstance(node.op, ast.Div):
                self.operators.add('/')
            elif isinstance(node.op, ast.Pow):
                self.operators.add('**')

        elif isinstance(node, ast.UnaryOp):
            self._check_node(node.operand)
            if isinstance(node.op, ast.USub):
                self.operators.add('unary-')
            elif isinstance(node.op, ast.UAdd):
                self.operators.add('unary+')

        elif isinstance(node, ast.Compare):
            self._check_node(node.left)
            for comparator in node.comparators:
                self._check_node(comparator)
            for op in node.ops:
                if isinstance(op, ast.Gt):
                    self.operators.add('>')
                elif isinstance(op, ast.Lt):
                    self.operators.add('<')
                elif isinstance(op, ast.GtE):
                    self.operators.add('>=')
                elif isinstance(op, ast.LtE):
                    self.operators.add('<=')
                elif isinstance(op, ast.Eq):
                    self.operators.add('==')
                elif isinstance(op, ast.NotEq):
                    self.operators.add('!=')

        elif isinstance(node, ast.BoolOp):
            for value in node.values:
                self._check_node(value)
            if isinstance(node.op, ast.And):
                self.operators.add('&')
            elif isinstance(node.op, ast.Or):
                self.operators.add('|')

        elif isinstance(node, ast.Constant):
            pass  # 常量，无需检查

        elif isinstance(node, ast.Expression):
            self._check_node(node.body)

        else:
            raise SyntaxError(f"不支持的语法: {ast.dump(node)}")

    def _eval_node(self, node: ast.AST, data: Dict[str, pd.DataFrame]) -> Any:
        """执行AST节点计算"""
        if isinstance(node, ast.Constant):
            return node.value

        elif isinstance(node, ast.Name):
            name = node.id
            if name in data:
                return data[name].copy()
            elif name in OPERATORS:
                return OPERATORS[name]
            else:
                raise NameError(f"未定义的名称: {name}")

        elif isinstance(node, ast.BinOp):
            left = self._eval_node(node.left, data)
            right = self._eval_node(node.right, data)

            if isinstance(node.op, ast.Add):
                return left + right
            elif isinstance(node.op, ast.Sub):
                return left - right
            elif isinstance(node.op, ast.Mult):
                return left * right
            elif isinstance(node.op, ast.Div):
                return left / right
            elif isinstance(node.op, ast.Pow):
                return left ** right
            else:
                raise SyntaxError(f"不支持的运算符: {type(node.op).__name__}")

        elif isinstance(node, ast.UnaryOp):
            operand = self._eval_node(node.operand, data)
            if isinstance(node.op, ast.USub):
                return -operand
            elif isinstance(node.op, ast.UAdd):
                return operand

        elif isinstance(node, ast.Compare):
            left = self._eval_node(node.left, data)
            results = []
            for op, comparator in zip(node.ops, node.comparators):
                right = self._eval_node(comparator, data)
                if isinstance(op, ast.Gt):
                    results.append(left > right)
                elif isinstance(op, ast.Lt):
                    results.append(left < right)
                elif isinstance(op, ast.GtE):
                    results.append(left >= right)
                elif isinstance(op, ast.LtE):
                    results.append(left <= right)
                elif isinstance(op, ast.Eq):
                    results.append(left == right)
                elif isinstance(op, ast.NotEq):
                    results.append(left != right)
            # 多个比较用&连接
            if len(results) == 1:
                return results[0].astype(float)
            result = results[0]
            for r in results[1:]:
                result = result & r
            return result.astype(float)

        elif isinstance(node, ast.BoolOp):
            values = [self._eval_node(v, data) for v in node.values]
            if isinstance(node.op, ast.And):
                result = values[0]
                for v in values[1:]:
                    result = result & v
                return result.astype(float)
            elif isinstance(node.op, ast.Or):
                result = values[0]
                for v in values[1:]:
                    result = result | v
                return result.astype(float)

        elif isinstance(node, ast.Call):
            func_name = node.func.id if isinstance(node.func, ast.Name) else None
            if func_name not in OPERATORS:
                raise NameError(f"未定义的算子: {func_name}")

            # 特殊处理需要额外参数的算子
            if func_name in ('delay', 'delta', 'ts_mean', 'ts_std', 'ts_min', 'ts_max',
                           'ts_rank', 'ts_sum', 'decay_linear'):
                # 需要x和d两个参数
                if len(node.args) != 2:
                    raise ValueError(f"{func_name}需要2个参数: (x, d)")
                x = self._eval_node(node.args[0], data)
                d = self._eval_node(node.args[1], data)
                if isinstance(d, pd.DataFrame):
                    d = int(d.iloc[0, 0])  # 取标量值
                return OPERATORS[func_name](x, int(d))

            elif func_name in ('ts_corr', 'ts_cov'):
                # 需要x, y, d三个参数
                if len(node.args) != 3:
                    raise ValueError(f"{func_name}需要3个参数: (x, y, d)")
                x = self._eval_node(node.args[0], data)
                y = self._eval_node(node.args[1], data)
                d = self._eval_node(node.args[2], data)
                if isinstance(d, pd.DataFrame):
                    d = int(d.iloc[0, 0])
                return OPERATORS[func_name](x, y, int(d))

            elif func_name == 'if_else':
                # 需要cond, x, y三个参数
                if len(node.args) != 3:
                    raise ValueError("if_else需要3个参数: (cond, x, y)")
                cond = self._eval_node(node.args[0], data)
                x = self._eval_node(node.args[1], data)
                y = self._eval_node(node.args[2], data)
                return OPERATORS['if_else'](cond, x, y)

            elif func_name == 'quantile':
                # 需要x和n两个参数
                if len(node.args) != 2:
                    raise ValueError("quantile需要2个参数: (x, n)")
                x = self._eval_node(node.args[0], data)
                n = self._eval_node(node.args[1], data)
                if isinstance(n, pd.DataFrame):
                    n = int(n.iloc[0, 0])
                return OPERATORS['quantile'](x, int(n))

            else:
                # 单参数算子: rank, zscore, abs, log, sign
                if len(node.args) != 1:
                    raise ValueError(f"{func_name}需要1个参数")
                x = self._eval_node(node.args[0], data)
                return OPERATORS[func_name](x)

        elif isinstance(node, ast.Expression):
            return self._eval_node(node.body, data)

        else:
            raise SyntaxError(f"不支持的语法: {ast.dump(node)}")
