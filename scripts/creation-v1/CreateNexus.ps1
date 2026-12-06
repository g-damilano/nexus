#requires -Version 5.1
# Local Git-byte-verified candidate only; no installer/publisher trust claim.
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'CreationLibrary.ps1')

function Show-CreationCandidate {
    Initialize-Creation
    $currentImageId=$script:CreationCurrentImage
    $form=$null;$timer=$null
    $state=[pscustomobject]@{Job=$null;InputData=$null;Stage='EDIT';Committed=$false;Attempts=0
        CloseRequested=$false;Uncertain=$false}
    try{
        $form=New-Object Windows.Forms.Form
        $form.Text='Nexus - create local candidate';$form.StartPosition='CenterScreen'
        $form.ClientSize=New-Object Drawing.Size(720,820);$form.MinimumSize=New-Object Drawing.Size(480,600)
        $form.Font=New-Object Drawing.Font('Segoe UI',12)
        $form.BackColor=Get-CreationColor 'canvas';$form.ForeColor=Get-CreationColor 'text'
        $form.AutoScaleMode='Dpi'
        $layout=New-Object Windows.Forms.FlowLayoutPanel
        $layout.Dock='Fill';$layout.FlowDirection='TopDown';$layout.WrapContents=$false
        $layout.AutoScroll=$true;$layout.Padding=New-Object Windows.Forms.Padding(24)
        $form.Controls.Add($layout)
        $mark=New-Object NexusFirstAccessV1.Mark
        $mark.Size=New-Object Drawing.Size(48,48);$mark.AccessibleName='Nexus canonical network mark';$mark.TabStop=$false
        $layout.Controls.Add($mark)
        foreach($text in @('Create a new local Nexus candidate',
            'Windows x64 / existing Docker Desktop Linux-amd64 / G: NTFS only. Local Git-byte custody, not signed publisher authentication. No infrastructure installation or start.',
            'Management is loopback-only. Persistent app state stays in a new Docker named volume on the existing G:-backed Docker store. The folder below holds bundle and private evidence, not a selectable Docker storage backend. Legacy033 remains the default; Advanced offers the qualified current95 candidate and explicit network allocation.')){
            $label=New-Object Windows.Forms.Label
            $label.Text=$text;$label.AutoSize=$true;$label.MaximumSize=New-Object Drawing.Size(650,0)
            $layout.Controls.Add($label)
        }
        $fields=@{}
        foreach($pair in @(@('Label','Instance label (display only)'),@('Root','New G: child folder (parent must exist)'),@('Port','Loopback management port (1024-65535)'))){
            $label=New-Object Windows.Forms.Label;$label.AutoSize=$true;$label.Text=$pair[1]
            $layout.Controls.Add($label)
            $field=New-Object Windows.Forms.TextBox
            $field.Name=$pair[0];$field.AccessibleName=$pair[1];$field.Width=650
            $field.MinimumSize=New-Object Drawing.Size(0,44);$field.MaxLength=180
            $layout.Controls.Add($field);$fields[$pair[0]]=$field
        }
        $fields.Label.Text='My Nexus'
        $advanced=New-Object Windows.Forms.CheckBox
        $advanced.Name='Advanced';$advanced.Text='Advanced candidate image and network'
        $advanced.AccessibleName=$advanced.Text;$advanced.AutoSize=$true
        $advanced.MinimumSize=New-Object Drawing.Size(0,44);$layout.Controls.Add($advanced)
        $options=New-Object Windows.Forms.FlowLayoutPanel
        $options.FlowDirection='TopDown';$options.WrapContents=$false;$options.AutoSize=$true
        $options.Visible=$false;$options.Width=650;$layout.Controls.Add($options)
        $current=New-Object Windows.Forms.CheckBox
        $current.Name='CurrentImage';$current.Text='Use qualified current95 instead of legacy033'
        $current.AccessibleName=$current.Text;$current.AutoSize=$true
        $current.MinimumSize=New-Object Drawing.Size(0,44);$options.Controls.Add($current)
        $networkLabel=New-Object Windows.Forms.Label
        $networkLabel.AutoSize=$true;$networkLabel.MaximumSize=New-Object Drawing.Size(600,0)
        $networkLabel.Text='Optional private IPv4 /28 network (blank keeps Docker default allocation). Choose an unused aligned subnet; Check validates the format, not a reservation.'
        $options.Controls.Add($networkLabel)
        $fields.NetworkSubnet=New-Object Windows.Forms.TextBox
        $fields.NetworkSubnet.Name='NetworkSubnet';$fields.NetworkSubnet.Width=600
        $fields.NetworkSubnet.MaxLength=18;$fields.NetworkSubnet.MinimumSize=New-Object Drawing.Size(0,44)
        $fields.NetworkSubnet.AccessibleName='Optional private IPv4 /28 network'
        $options.Controls.Add($fields.NetworkSubnet)
        $advanced.Add_CheckedChanged({$options.Visible=$advanced.Checked}.GetNewClosure())
        $review=New-Object Windows.Forms.Label
        $review.AutoSize=$true;$review.MaximumSize=New-Object Drawing.Size(650,0)
        $review.Name='Review';$review.Text='Enter a fresh folder and unused port. No instance creation requested.'
        $layout.Controls.Add($review)
        $consent=New-Object Windows.Forms.CheckBox
        $consent.Name='Consent';$consent.AutoSize=$true;$consent.MinimumSize=New-Object Drawing.Size(650,44)
        $consent.MaximumSize=New-Object Drawing.Size(650,0);$consent.Enabled=$false
        $consent.Text='I approve these new resources. Creation cannot be cancelled. On launch failure the existing core may stop ONLY this exact new owned instance; no deletion/adoption. Resources and evidence are retained according to the actual core outcome.'
        $consent.AccessibleName='Approve new resources and non-cancellable creation consequences'
        $layout.Controls.Add($consent)
        $buttons=@{}
        foreach($pair in @(@('Check','Check prerequisites (no creation)'),@('Create','Create this new instance'),
            @('Handoff','Open protected first access (no automatic Read)'),@('Close','Cancel / close'))){
            $button=New-Object Windows.Forms.Button;$button.Name=$pair[0];$button.Text=$pair[1]
            $button.AccessibleName=$pair[1];$button.Size=New-Object Drawing.Size(650,44)
            if($pair[0] -eq 'Create'){$button.BackColor=Get-CreationColor 'action';$button.ForeColor=[Drawing.Color]::White}
            $button.Enabled=$pair[0] -in @('Check','Close')
            $layout.Controls.Add($button);$buttons[$pair[0]]=$button
        }
        $status=New-Object Windows.Forms.Label
        $status.Name='Status';$status.AccessibleName='Creation status';$status.AutoSize=$true
        $status.MaximumSize=New-Object Drawing.Size(650,0);$status.Text='No creation requested.'
        $layout.Controls.Add($status)
        $form.CancelButton=$buttons.Close
        $form.Add_Resize({
            $width=[Math]::Max(380,$form.ClientSize.Width-64)
            foreach($c in $layout.Controls){if($c -ne $mark){$c.Width=$width;$c.MaximumSize=New-Object Drawing.Size($width,0)}}
            foreach($c in $options.Controls){$c.Width=$width-8;$c.MaximumSize=New-Object Drawing.Size(($width-8),0)}
        }.GetNewClosure())
        $unknown={
            $state.Uncertain=$true;$buttons.Check.Enabled=$false;$buttons.Create.Enabled=$false;$buttons.Handoff.Enabled=$false
            $status.Text='UNKNOWN. Resources may exist. Private attempt/evidence retained. No retry, cleanup or adoption requested.'
        }.GetNewClosure()
        $buttons.Check.Add_Click({
            if($state.Job -or $state.Committed){return}
            try{
                $state.InputData=Get-CreationInput $fields.Label.Text $fields.Root.Text $fields.Port.Text $current.Checked $fields.NetworkSubnet.Text
                foreach($f in $fields.Values){$f.ReadOnly=$true}
                $current.Enabled=$false;$advanced.Enabled=$false
                $buttons.Check.Enabled=$false;$state.Stage='PREFLIGHT'
                $status.Text='Checking fixed local prerequisites. No instance creation requested.'
                $state.Job=Start-CreationChild $state.InputData 'PREFLIGHT'
            }catch{$buttons.Check.Enabled=$false;$status.Text='Blocked: verify fresh G: folder, label, unused port, source and supported prerequisites. No creation requested.'}
        }.GetNewClosure())
        $consent.Add_CheckedChanged({
            $buttons.Create.Enabled=($consent.Checked -and $state.Stage -ceq 'READY' -and -not $state.Committed -and -not $state.Job)
        }.GetNewClosure())
        $buttons.Create.Add_Click({
            if($state.Committed -or $state.Job -or $state.Stage -cne 'READY' -or -not $consent.Checked){return}
            $state.Committed=$true;$state.Attempts++;$state.Stage='CREATE'
            $buttons.Create.Enabled=$false;$consent.Enabled=$false
            $status.Text='Creation committed. Cannot cancel or close yet; minimizing is safe. Core may stop only its exact new instance on launch failure. Waiting for terminal child and stream proof.'
            try{
                New-CreationAttempt $state.InputData
                $state.Job=Start-CreationChild $state.InputData 'CREATE'
            }catch{& $unknown}
        }.GetNewClosure())
        $buttons.Handoff.Add_Click({
            if($state.Job -or $state.Stage -cne 'VERIFIED' -or $state.Uncertain){return}
            $buttons.Handoff.Enabled=$false;$state.Stage='HANDOFF'
            $status.Text='Verifying fresh authority/source/health before opening protected first access. No automatic Read or login.'
            try{$state.Job=Start-CreationChild $state.InputData 'HANDOFF'}catch{& $unknown}
        }.GetNewClosure())
        $buttons.Close.Add_Click({$form.Close()}.GetNewClosure())
        $form.Add_FormClosing({
            param($sender,$event)
            if($state.Job -or [NexusCreationV1.Child]::CustodyCount -gt 0){
                $event.Cancel=$true
                if($state.Committed){
                    $status.Text='Creation has started and cannot safely be cancelled. Resources may already exist. Close/Escape deferred; minimize while custody remains pending.'
                }else{
                    $state.CloseRequested=$true
                    $status.Text='No creation requested. Waiting for the owned read-only prerequisite child and streams before closing.'
                }
            }
        }.GetNewClosure())
        $timer=New-Object Windows.Forms.Timer;$timer.Interval=50
        $timer.Add_Tick({
            try{
                if(-not $state.Job -and [NexusCreationV1.Child]::CustodyCount -gt 0){
                    $state.Job=[NexusCreationV1.Child]::Snapshot()[0];& $unknown
                }
                $job=$state.Job
                if(-not $job){return}
                if(-not $job.Terminal){
                    if($job.StartupUncertain){$status.Text='UNKNOWN startup custody. Keep this window open; owned child/stream references retained. No retry or cleanup.'}
                    elseif($job.Seconds -ge 60){$status.Text='Still pending / outcome unknown after 60 seconds. This is an observation warning, not a deadline or safe abandonment. Multiple core commands can each wait 45 seconds; health reads may also stall. Minimize; custody retained.'}
                    return
                }
                $job.Evaluate();$outcome=$job.Outcome;$verified=$job.Verified
                if(-not $job.Release()){& $unknown;return}
                $state.Job=$null
                if($state.CloseRequested -and -not $state.Committed){$form.Close();return}
                switch -CaseSensitive ($outcome){
                    'PREFLIGHT_READY' {
                        if(-not $verified){& $unknown;return}
                        $state.Stage='READY';$consent.Enabled=$true
                        $d=$state.InputData
                        $imageName=if($d.ImageId -ceq $currentImageId){'current95'}else{'legacy033'}
                        $networkName=if($d.NetworkSubnet){$d.NetworkSubnet}else{'Docker default allocation'}
                        $review.Text="Review: $($d.Label); folder $($d.Root); URL http://127.0.0.1:$($d.Port); image $imageName; network $networkName. New resources: $($d.Name)-management / -state / -network. Owned by this new local attempt. No auto-start policy, deletion, adoption or infrastructure start."
                        $status.Text='Prerequisites observed. Core rechecks at creation; readiness does not reserve the port or names. Explicit approval required.'
                        [void]$consent.Focus()
                    }
                    'CREATOR_REPORTED_HEALTHY' {
                        $state.Stage='VERIFY';$status.Text='Creator finished; verifying fresh authenticated ownership, source and health. Not yet accepted.'
                        $state.Job=Start-CreationChild $state.InputData 'VERIFY'
                    }
                    'FRESH_VERIFIED' {
                        $state.Stage='VERIFIED';$buttons.Handoff.Enabled=$true
                        $status.Text="Fresh instance verified at http://127.0.0.1:$($state.InputData.Port). Not signed in. Open protected first access explicitly; it will not automatically Read."
                        [void]$buttons.Handoff.Focus()
                    }
                    'HANDOFF_CLOSED' {
                        if(-not $verified){& $unknown;return}
                        # Reopen only this frozen instance through the same fresh
                        # authority/source/boot/health checks, never creation.
                        $state.Stage='VERIFIED'
                        $buttons.Handoff.Text='Reopen protected first access (same instance)'
                        $buttons.Handoff.AccessibleName=$buttons.Handoff.Text
                        $buttons.Handoff.Enabled=$true
                        $status.Text='Protected first access closed. Reopen it here for the same instance; existing code expiry still applies. Sign-in is not checked here. No automatic login, restart or code reissue.'
                        [void]$buttons.Handoff.Focus()
                    }
                    default {& $unknown}
                }
            }catch{& $unknown}
        }.GetNewClosure())
        $form.Add_Shown({[void]$fields.Label.Focus();$timer.Start()}.GetNewClosure())
        # Do not dispose controls/timer or abandon references on an unexpected
        # modal return while any child remains owned.
        [void]$form.ShowDialog()
        if($state.Job -or [NexusCreationV1.Child]::CustodyCount -gt 0){
            throw 'creation_modal_custody_unavailable'
        }
    }finally{
        # A failing modal must not leave callbacks initiating follow-on work
        # behind the visible emergency-custody form. Child ownership stays in
        # the native registry; stopping this UI timer never stops its process.
        if($timer){$timer.Stop();$timer.Dispose()}
        if(-not $state.Job -and [NexusCreationV1.Child]::CustodyCount -eq 0){
            if($form){$form.Dispose()}
        }
    }
}
if($MyInvocation.InvocationName -ne '.'){
    try{Show-CreationCandidate}
    catch{
        # No raw payload/exception/console fallback.
        if(('NexusCreationV1.Child' -as [type]) -and [NexusCreationV1.Child]::CustodyCount -gt 0){
            # Visible emergency custody, never hidden process abandonment.
            $fallback=New-Object Windows.Forms.Form
            $fallback.Text='Nexus - UNKNOWN creation custody'
            $fallback.ClientSize=New-Object Drawing.Size(680,240)
            $label=New-Object Windows.Forms.Label
            $label.SetBounds(24,24,632,130)
            $label.Text='UNKNOWN creation outcome after interface failure. Owned child references retained. Do not retry or adopt. Close remains deferred until terminal child and stream proof; minimize while pending.'
            $fallback.Controls.Add($label)
            $close=New-Object Windows.Forms.Button;$close.Text='Close (only after custody released)'
            $close.SetBounds(24,170,632,44);$fallback.Controls.Add($close)
            $close.Add_Click({$fallback.Close()}.GetNewClosure())
            $fallback.Add_FormClosing({param($s,$e) if([NexusCreationV1.Child]::CustodyCount -gt 0){$e.Cancel=$true}})
            $poll=New-Object Windows.Forms.Timer;$poll.Interval=100
            $poll.Add_Tick({
                foreach($child in [NexusCreationV1.Child]::Snapshot()){
                    if($child.Terminal){[void]$child.Release()}
                }
                if([NexusCreationV1.Child]::CustodyCount -eq 0){$label.Text='UNKNOWN outcome. Child and stream custody released. Resources/evidence retained; no retry or handoff.'}
            }.GetNewClosure())
            $poll.Start()
            try{[void]$fallback.ShowDialog()}finally{
                if([NexusCreationV1.Child]::CustodyCount -eq 0){$poll.Stop();$poll.Dispose();$fallback.Dispose()}
            }
        }
        exit 1
    }
}
