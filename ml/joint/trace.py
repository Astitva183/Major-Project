"""Numerical forward pass and checked loss Jacobian. No student labels or updates."""

from dataclasses import replace

import torch
from torch.nn import functional as F

from ml.joint.model import RELATIONS


def trace(model, x, index):
    d = model.data
    model.data = replace(d, values=d.values.clone().requires_grad_())
    try:
        return walkthrough(model, x, index)
    finally:
        model.data = d


def walkthrough(model, x, index):
    d = model.data
    j = index["codes"].index("15-2021.00")
    logits, p, msg, weights, h, g, f, s = model.components(x)
    mask = d.mask[j]
    a = weights[j, 0, mask]
    m = msg[j, mask]
    ids = d.ids[j, mask]
    types = d.types[j, mask]
    v = d.values[j, mask]
    i = int(a.argmax())
    proj = model.semantic(d.vectors)[ids]
    typed = proj + model.relations[types]
    torch.testing.assert_close(typed + v[:, None] * model.scale, m)
    energy = m @ p[0] / 32**0.5
    torch.testing.assert_close(energy.softmax(0), a)
    torch.testing.assert_close(a @ m, h[0, j])
    concat = torch.cat((g[0, j], f[0, j]))
    parts = (concat * model.head.weight[0]).reshape(8, 8).sum(1)
    offset = model.head.bias[0] + model.bias[j]
    torch.testing.assert_close(parts.sum() + offset, s[0, j])
    # Differentiate the scalar score. A real label would scale this by dL/ds.
    wg, wf = model.head.weight[0].chunk(2)
    r = wg * p[0]
    eta = a * ((m - h[0, j]) @ r)
    dm = a[:, None] * r + eta[:, None] * p / 32**0.5
    dp = wg * h[0, j] + wf * model.factor[j] + eta @ m / 32**0.5
    dv = dm @ model.scale
    actual = torch.autograd.grad(
        s[0, j],
        (
            msg,
            p,
            model.factor,
            d.values,
            model.semantic.weight,
            model.relations,
            model.scale,
            model.student.weight,
        ),
    )
    learned = [
        dm,
        dp,
        wf * p[0],
        dv,
        dm.T @ d.vectors[ids],
        torch.zeros_like(model.relations).index_add_(0, types, dm),
        v @ dm,
        dp[:, None] * x,
    ]
    checked = [actual[0][j, mask], actual[1][0], actual[2][j], actual[3][j, mask], *actual[4:]]
    for manual, automatic in zip(learned, checked, strict=True):
        torch.testing.assert_close(manual, automatic, atol=2e-6, rtol=1e-5)

    # Evaluate the full loss function over its domain, without assigning a response.
    z = logits[0, j].detach()
    probe = s[0, j].detach().requires_grad_()
    gaps = model.gaps.detach().requires_grad_()
    cuts = F.pad(F.softplus(gaps).cumsum(0), (1, 0))
    cuts = cuts - cuts.mean()
    torch.testing.assert_close(probe - cuts, z)
    curve = {}
    for y in range(1, 6):
        target = (torch.arange(1, 5) < y).float()
        loss = F.binary_cross_entropy_with_logits(probe - cuts, target)
        delta, gap_grad = torch.autograd.grad(loss, (probe, gaps), retain_graph=True)
        torch.testing.assert_close(delta, (z.sigmoid() - target).mean())
        curve[y] = dict(
            bce=loss.item(),
            d_score=delta.item(),
            d_gaps=gap_grad.tolist(),
            d_edge=(delta * dv[i]).item(),
        )
    return dict(
        fictional=True,
        job=index["codes"][j],
        panel_index=j,
        x=x[0].tolist(),
        student_first=p[0, :4].tolist(),
        slot=i,
        concept=index["names"][ids[i]],
        projection_first=proj[i, :4].tolist(),
        typed_first=typed[i, :4].tolist(),
        message_first=m[i, :4].tolist(),
        energy=energy[i].item(),
        normalizer=energy.exp().sum().item(),
        attention=a[i].item(),
        context_first=h[0, j, :4].tolist(),
        factor_norm=model.factor[j].norm().item(),
        graph_product_first=g[0, j, :4].tolist(),
        factor_product_first=f[0, j, :4].tolist(),
        head_blocks_of_eight=parts.tolist(),
        offset=offset.item(),
        score=probe.item(),
        cuts=cuts.tolist(),
        logits=z.tolist(),
        tails=z.sigmoid().tolist(),
        rating=(1 + logits[0].sigmoid().sum(-1))[j].item(),
        ds_denergy=eta[i].item(),
        ds_dmessage_first=dm[i, :4].tolist(),
        ds_dvalue=dv[i].item(),
        ds_dstudent_first=dp[:4].tolist(),
        ds_dfactor_norm=learned[2].norm().item(),
        conditional_losses_no_observed_response=curve,
        neighbors=[
            dict(
                slot=k,
                concept=index["names"][c],
                row=int(c),
                relation=RELATIONS[types[k]],
                value=v[k].item(),
                attention=a[k].item(),
            )
            for k, c in enumerate(ids)
        ],
    )
