"""Small checks for the exercises. Each takes what you wrote and says what is wrong with it.

    from checks import check_softmax
    check_softmax(softmax)

They look at shapes and at answers that are known without any training. Passing means "nothing
obvious is wrong", not "done".
"""

import math
from collections.abc import Callable
from typing import Any

import torch
from torch import Tensor


def _same(found: Any, wanted: Tensor, what: str, tolerance: float = 1e-4) -> None:
    assert isinstance(found, Tensor), f"{what}: expected a tensor, got {type(found).__name__}"
    assert found.shape == wanted.shape, (
        f"{what}: the shape is {tuple(found.shape)}, expected {tuple(wanted.shape)}"
    )
    assert not torch.isnan(found).any(), f"{what}: there are NaN in it"
    apart = (found.detach().double() - wanted.double()).abs().max().item()
    assert apart <= tolerance, f"{what}: off by up to {apart:.4g}"


def _passed(what: str) -> None:
    print(f"✓ {what}")


# ---------- lesson 1: a linear classifier by hand ---------------------------------------------


def check_softmax(softmax: Callable[[Tensor], Tensor]) -> None:
    """(rows, classes) of any numbers in, the same shape of probabilities out."""
    draw = torch.Generator().manual_seed(1)
    scores = torch.randn(7, 5, generator=draw) * 3
    found = softmax(scores)
    _same(found, torch.softmax(scores, dim=1), "softmax of random scores")
    large = torch.tensor([[1000.0, 0.0, 0.0, 0.0, 0.0]])
    _same(softmax(large), torch.tensor([[1.0, 0, 0, 0, 0]]), "softmax of a very large score")
    _passed("softmax: rows add up to 1, and large scores do not overflow")


def check_loss(loss: Callable[[Tensor, Tensor], Tensor]) -> None:
    """Scores (rows, 5) before the softmax, and classes (rows,) from 0 to 4 in; one number out."""
    classes = torch.tensor([0, 1, 2, 3, 4, 4])
    found = loss(torch.zeros(6, 5), classes)
    _same(found, torch.tensor(math.log(5)), "all scores equal, so the loss must be ln 5")
    draw = torch.Generator().manual_seed(2)
    scores = torch.randn(6, 5, generator=draw)
    wanted = torch.nn.functional.cross_entropy(scores, classes)
    _same(loss(scores, classes), wanted, "the mean over the rows")
    hopeless = torch.tensor([[200.0, 0, 0, 0, 0]])
    _same(loss(hopeless, torch.tensor([1])), torch.tensor(200.0), "very sure and wrong", 0.01)
    _passed("loss: ln 5 when it knows nothing, and finite when it is sure and wrong")


def check_gradient(
    gradient: Callable[[Tensor, Tensor, Tensor, Tensor], tuple[Tensor, Tensor]],
) -> None:
    """Your formula against autograd.

    ``gradient(inputs, classes, weights, bias)``: inputs (rows, n), classes (rows,), weights
    (n, 5), bias (5,). It returns the gradients of the mean loss for the weights and the bias.
    """
    draw = torch.Generator().manual_seed(3)
    inputs = torch.randn(11, 20, generator=draw)
    classes = torch.randint(0, 5, (11,), generator=draw)
    weights = torch.randn(20, 5, generator=draw).requires_grad_()
    bias = torch.randn(5, generator=draw).requires_grad_()
    torch.nn.functional.cross_entropy(inputs @ weights + bias, classes).backward()
    assert weights.grad is not None and bias.grad is not None
    found = gradient(inputs, classes, weights.detach(), bias.detach())
    assert len(found) == 2, "expected two gradients: for the weights and for the bias"
    _same(found[0], weights.grad, "gradient of the weights")
    _same(found[1], bias.grad, "gradient of the bias")
    _passed("gradient: yours and autograd's are the same")


# ---------- lesson 2: Dataset and batches -----------------------------------------------------


def check_batch(inputs: Tensor, classes: Tensor, mask: Tensor, lengths: list[int]) -> None:
    """A batch of whole sentences, padded to the longest.

    ``inputs`` (sentences, longest, features), ``classes`` and ``mask`` (sentences, longest). The
    mask is True where there is a syllable. ``lengths``: how many syllables each sentence has.
    """
    size = (len(lengths), max(lengths))
    assert inputs.ndim == 3 and tuple(inputs.shape[:2]) == size, (
        f"inputs: the shape is {tuple(inputs.shape)}, expected {(*size, 'features')}"
    )
    assert inputs.dtype == torch.float32, f"inputs: {inputs.dtype}, the layers want float32"
    assert tuple(mask.shape) == size, f"mask: the shape is {tuple(mask.shape)}, expected {size}"
    assert mask.dtype == torch.bool, f"mask: {mask.dtype}, expected bool"
    assert mask.sum(dim=1).tolist() == lengths, "mask: a sentence has not as many True as syllables"
    first = torch.arange(size[1])[None] < torch.tensor(lengths)[:, None]
    assert torch.equal(mask.cpu(), first), "mask: the syllables must come first, then the padding"
    assert not torch.isnan(inputs).any(), "inputs: there are NaN, and one is enough to spoil a loss"
    assert tuple(classes.shape) == size, f"classes: the shape is {tuple(classes.shape)}"
    assert classes.dtype == torch.int64, f"classes: {classes.dtype}, cross_entropy wants int64"
    real = classes[mask]
    assert 0 <= int(real.min()) and int(real.max()) <= 4, "classes: tones 1 to 5 are classes 0 to 4"
    _passed("batch: shapes, types, mask and classes fit")


def check_padding_is_ignored(
    model: Callable[[Tensor, Tensor], Tensor], inputs: Tensor, mask: Tensor
) -> None:
    """``model(inputs, mask)`` must say the same about the syllables, whatever is in the padding."""
    assert not mask.all(), "this batch has no padding, take sentences of different lengths"
    if isinstance(model, torch.nn.Module):
        assert not model.training, "call model.eval() first, or dropout changes the answers"
    garbage = torch.where(mask[..., None], inputs, torch.full_like(inputs, 1000.0))
    with torch.no_grad():
        before, after = model(inputs, mask), model(garbage, mask)
    _same(after[mask], before[mask], "the answers change with what is in the padding", 1e-3)
    _passed("padding: it does not leak into the answers")
